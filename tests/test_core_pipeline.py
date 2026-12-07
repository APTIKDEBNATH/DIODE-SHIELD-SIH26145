"""
test_core_pipeline.py
Unit and end-to-end integration tests for DIODE-SHIELD core unidirectional detection engine.
"""

import os
import sys
import unittest
import numpy as np

sys.path.insert(0, os.getcwd())

from backend.engine.feature_extractor import FEATURE_NAMES, UnidirectionalFeatureExtractor, string_shannon_entropy
from backend.engine.flow_table import UnidirectionalFlowTable
from backend.engine.inference_engine import HybridDetectionEngine
from backend.engine.pcap_reader import PacketMeta, read_pcap
from backend.engine.periodicity_detector import PeriodicityDetector
from backend.utils.diode_guard import DiodeGuard, DiodeViolationError


class TestDiodeShieldCore(unittest.TestCase):
    def test_zero_tx_diode_guard(self):
        guard = DiodeGuard()
        guard.record_rx(512)
        snap = guard.snapshot()
        self.assertTrue(snap["zero_tx_verified"])
        self.assertEqual(snap["tx_bytes"], 0)
        with self.assertRaises(DiodeViolationError):
            guard.block_outbound("10.0.0.1")

    def test_shannon_entropy_math(self):
        self.assertAlmostEqual(string_shannon_entropy("aaaa"), 0.0, places=5)
        self.assertGreater(string_shannon_entropy("a9f4k2x8q1z7p3m6"), 3.8)

    def test_periodicity_autocorrelation_beacon(self):
        detector = PeriodicityDetector(min_events=8)
        base = 1764700000.0
        score = 0.0
        for i in range(10):
            score = detector.record_and_score("10.8.0.143", "203.0.113.88", 8443, base + i * 60.0)
        self.assertGreater(score, 0.70)

    def test_flow_aggregation_and_42_features(self):
        table = UnidirectionalFlowTable(inactive_timeout=15.0, active_timeout=60.0)
        extractor = UnidirectionalFeatureExtractor()
        for i in range(5):
            pkt = PacketMeta(
                timestamp=100.0 + i * 0.1,
                length=128 + i * 10,
                src_ip="10.24.18.7",
                dst_ip="10.24.0.12",
                src_port=51422,
                dst_port=443,
                proto=6,
                tcp_flags=0x02 if i == 0 else 0x18,
            )
            self.assertEqual(table.ingest_packet(pkt), [])

        flushed = table.flush_all()
        self.assertEqual(len(flushed), 1)
        feat = extractor.extract(flushed[0])
        self.assertEqual(len(feat), 42)
        self.assertEqual(list(feat.keys()), FEATURE_NAMES)
        self.assertAlmostEqual(feat["syn_ratio"], 0.2, places=4)

    def test_pcap_end_to_end_scenarios(self):
        syn_pcap = os.path.join("data", "pcaps", "scenario_1_syn_flood.pcap")
        dns_pcap = os.path.join("data", "pcaps", "scenario_3_dns_tunnel.pcap")
        c2_pcap = os.path.join("data", "pcaps", "scenario_2_c2_beacon.pcap")

        if not os.path.exists(syn_pcap):
            self.skipTest("Run scripts/generate_synthetic_lab.py first")

        engine = HybridDetectionEngine()
        res_syn = engine.process_pcap(syn_pcap)
        self.assertTrue(res_syn["diode_integrity"]["zero_tx_verified"])
        self.assertGreaterEqual(res_syn["total_alerts"], 1)
        self.assertEqual(res_syn["top_k_alerts"][0].label_id, 1)

        engine_dns = HybridDetectionEngine()
        res_dns = engine_dns.process_pcap(dns_pcap)
        self.assertGreaterEqual(res_dns["total_alerts"], 1)
        self.assertEqual(res_dns["top_k_alerts"][0].label_id, 3)

        engine_c2 = HybridDetectionEngine()
        res_c2 = engine_c2.process_pcap(c2_pcap)
        self.assertGreaterEqual(res_c2["total_alerts"], 1)
        self.assertTrue(any(a.label_id == 2 for a in res_c2["top_k_alerts"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)

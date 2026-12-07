"""
inference_engine.py
Multi-tier hybrid detection engine combining fast-path deterministic rules,
calibrated gradient-boosted classification, IsolationForest zero-day anomaly scoring,
and Precision@K ranked alert queue generation.
"""

from dataclasses import dataclass
import json
import os
import pickle
import time
from typing import Dict, List, Optional, Tuple
import numpy as np

from backend.engine.feature_extractor import FEATURE_NAMES, UnidirectionalFeatureExtractor
from backend.engine.flow_table import UniFlow, UnidirectionalFlowTable
from backend.engine.pcap_reader import PacketMeta, read_pcap
from backend.explainers.attribution_explainer import ForensicExplainer, LABEL_KEY_BY_ID
from backend.utils.diode_guard import DiodeGuard


@dataclass
class AlertRecord:
    alert_id: str
    timestamp: float
    label_id: int
    classification: str
    severity: str
    mitre_id: str
    mitre_name: str
    five_tuple: str
    confidence: float
    tier: str
    primary_trigger: str
    shap_attributions: List[Tuple[str, float]]
    guidance: str


class HybridDetectionEngine:
    """End-to-end offline unidirectional threat inference and Precision@K triage engine."""

    def __init__(self, config_path: str = "configs/detector_config.json", mitre_path: str = "configs/mitre_mapping.json"):
        with open(config_path, "r", encoding="utf-8") as fh:
            self.config = json.load(fh)

        ft_cfg = self.config["flow_table"]
        self.flow_table = UnidirectionalFlowTable(
            inactive_timeout=ft_cfg["inactive_timeout_sec"],
            active_timeout=ft_cfg["active_timeout_sec"],
            max_flows=ft_cfg["max_flows"],
        )
        self.extractor = UnidirectionalFeatureExtractor(
            entropy_window_sec=self.config["sliding_window"]["entropy_window_sec"]
        )
        self.explainer = ForensicExplainer(mitre_path=mitre_path)
        self.diode_guard = DiodeGuard()

        self.classifier = None
        self.iso_forest = None
        self.baseline_mean = np.zeros(len(FEATURE_NAMES), dtype=np.float64)
        self.baseline_std = np.ones(len(FEATURE_NAMES), dtype=np.float64)

        self._try_load_models()

    def _try_load_models(self) -> None:
        models_dir = self.config["paths"]["models_dir"]
        bundle_path = os.path.join(models_dir, "diode_hybrid_bundle.pkl")
        if os.path.exists(bundle_path):
            with open(bundle_path, "rb") as fh:
                bundle = pickle.load(fh)
            self.classifier = bundle["classifier"]
            self.iso_forest = bundle["iso_forest"]
            self.baseline_mean = bundle["baseline_mean"]
            self.baseline_std = bundle["baseline_std"]

    def _fast_path_rule(self, f: Dict[str, float]) -> Optional[Tuple[int, float, str, str]]:
        th = self.config["detection_thresholds"]
        if f["dst_port_entropy"] >= 3.8 and f["fan_out_ratio"] >= 0.5 and f["syn_ratio"] >= 0.8:
            return 5, 0.935, "TIER-2 FAN-OUT SCORER", f"dst_port_entropy={f['dst_port_entropy']:.2f}, fan_out={f['fan_out_ratio']:.2f}"
        if f["packet_count"] >= 20 and f["syn_ratio"] >= th["syn_flood_syn_ratio"] and f["packets_per_sec"] >= th["syn_flood_min_pps"]:
            return 1, 0.992, "TIER-1 FAST-PATH", f"syn_ratio={f['syn_ratio']:.2f}, pps={f['packets_per_sec']:.0f}"
        if f["periodicity_autocorr"] >= self.config["periodicity"]["autocorr_threshold"]:
            return 2, 0.945, "TIER-4 AUTOCORR/FFT", f"periodicity_autocorr={f['periodicity_autocorr']:.2f}"
        if f["is_dns"] > 0.5 and f["dns_query_entropy"] >= th["dns_tunnel_entropy_min"] and (
            f["dns_query_length"] >= th["dns_tunnel_query_len_min"] or f["dns_record_type"] == 16.0
        ):
            return 3, 0.962, "TIER-4 DNS NLP", f"dns_entropy={f['dns_query_entropy']:.2f}, len={int(f['dns_query_length'])}"
        return None

    def score_flow(self, flow: UniFlow) -> Optional[AlertRecord]:
        feat = self.extractor.extract(flow)
        vec = self.extractor.to_vector(feat)
        src_ip, src_port, dst_ip, dst_port, proto = flow.key
        proto_str = "TCP" if proto == 6 else "UDP" if proto == 17 else "ICMP"
        tuple_str = f"{src_ip}:{src_port} -> {dst_ip}:{dst_port} / {proto_str}"

        rule_hit = self._fast_path_rule(feat)
        label_id = 0
        confidence = 0.0
        tier = "TIER-0 NOMINAL"
        trigger = "Nominal header distribution"

        if self.classifier is not None:
            probs = self.classifier.predict_proba(vec.reshape(1, -1))[0]
            pred_cls = int(np.argmax(probs))
            pred_prob = float(probs[pred_cls])
            if pred_cls != 0 and pred_prob >= 0.55:
                label_id = pred_cls
                confidence = pred_prob
                tier = "TIER-2 CALIBRATED GBDT"
                top_feat = max(
                    [(k, abs((feat[k] - self.baseline_mean[i]) / max(self.baseline_std[i], 1e-6))) for i, k in enumerate(FEATURE_NAMES)],
                    key=lambda x: x[1],
                )
                trigger = f"{top_feat[0]}={feat[top_feat[0]]:.2f}"

        if rule_hit is not None:
            r_cls, r_prob, r_tier, r_trig = rule_hit
            if label_id == 0 or r_prob >= confidence:
                label_id, confidence, tier, trigger = r_cls, r_prob, r_tier, r_trig

        # Tier 3 unsupervised zero-day outlier fallback
        if label_id == 0 and self.iso_forest is not None:
            outlier_pred = int(self.iso_forest.predict(vec.reshape(1, -1))[0])
            score = float(-self.iso_forest.score_samples(vec.reshape(1, -1))[0])
            if outlier_pred == -1 and score > 0.62:
                label_id = 7  # Flag as high-risk behavioral anomaly / staging
                confidence = min(0.89, 0.55 + score * 0.35)
                tier = "TIER-3 ISOLATION FOREST"
                trigger = f"zero_day_outlier_score={score:.2f}"

        if label_id == 0:
            return None

        mitre = self.explainer.enrich_mitre(label_id)
        if self.classifier is not None:
            shap_vals = self.explainer.explain(
                vec, self.baseline_mean, self.baseline_std, self.classifier.predict_proba, label_id
            )
        else:
            shap_vals = [(trigger.split("=")[0], round(confidence * 0.5, 3))]

        return AlertRecord(
            alert_id=f"DS-{int(flow.last_ts * 1000) % 10_000_000}-{abs(hash(tuple_str)) % 90 + 10}",
            timestamp=flow.last_ts,
            label_id=label_id,
            classification=mitre["classification"],
            severity=mitre["severity"],
            mitre_id=mitre["mitre_id"],
            mitre_name=mitre["mitre_name"],
            five_tuple=tuple_str,
            confidence=round(confidence * 100.0, 1),
            tier=tier,
            primary_trigger=trigger,
            shap_attributions=shap_vals,
            guidance=mitre["guidance"],
        )

    def process_pcap(self, pcap_path: str, top_k: int = 50) -> Dict[str, object]:
        """Process a read-only PCAP file through the unidirectional pipeline and return Precision@K ranked alerts."""
        alerts: List[AlertRecord] = []
        for pkt in read_pcap(pcap_path):
            self.diode_guard.record_rx(pkt.length)
            for expired in self.flow_table.ingest_packet(pkt):
                alert = self.score_flow(expired)
                if alert is not None:
                    alerts.append(alert)

        for remaining in self.flow_table.flush_all():
            alert = self.score_flow(remaining)
            if alert is not None:
                alerts.append(alert)

        self.diode_guard.assert_zero_tx()
        alerts.sort(key=lambda a: a.confidence, reverse=True)
        return {
            "pcap": pcap_path,
            "diode_integrity": self.diode_guard.snapshot(),
            "total_alerts": len(alerts),
            "top_k_alerts": alerts[:top_k],
        }

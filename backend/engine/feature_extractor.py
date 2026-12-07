"""
feature_extractor.py
Extracts the 42 strictly unidirectional flow metadata features specified in SIH26145 Section 7.1.
Zero reliance on reverse-path packets or plaintext payloads.
"""

from collections import Counter, deque
import math
from typing import Deque, Dict, List, Tuple
import numpy as np
from backend.engine.flow_table import UniFlow
from backend.engine.periodicity_detector import PeriodicityDetector

FEATURE_NAMES: List[str] = [
    "proto_num",
    "dst_port",
    "flow_duration",
    "packet_count",
    "byte_count",
    "packets_per_sec",
    "bytes_per_sec",
    "pkt_size_min",
    "pkt_size_max",
    "pkt_size_mean",
    "pkt_size_std",
    "pkt_size_skew",
    "iat_min",
    "iat_max",
    "iat_mean",
    "iat_std",
    "iat_skew",
    "iat_coeff_variation",
    "syn_count",
    "fin_count",
    "rst_count",
    "psh_count",
    "ack_count",
    "syn_ratio",
    "psh_ratio",
    "rst_ratio",
    "src_ip_entropy",
    "dst_port_entropy",
    "is_dns",
    "dns_query_length",
    "dns_query_entropy",
    "dns_subdomain_depth",
    "dns_vowel_ratio",
    "dns_digit_ratio",
    "dns_record_type",
    "is_tls_handshake",
    "tls_cipher_suites_cnt",
    "tls_extensions_cnt",
    "tls_has_sni",
    "ja3_is_known_malicious",
    "periodicity_autocorr",
    "fan_out_ratio",
]


def shannon_entropy_counter(counts: Counter) -> float:
    total = sum(counts.values())
    if total <= 0:
        return 0.0
    ent = 0.0
    for c in counts.values():
        if c > 0:
            p = c / total
            ent -= p * math.log2(p)
    return ent


def string_shannon_entropy(text: str) -> float:
    if not text:
        return 0.0
    return shannon_entropy_counter(Counter(text))


def _safe_skew(arr: np.ndarray) -> float:
    if len(arr) < 3:
        return 0.0
    std = float(np.std(arr))
    if std <= 1e-9:
        return 0.0
    mean = float(np.mean(arr))
    return float(np.mean(((arr - mean) / std) ** 3))


class UnidirectionalFeatureExtractor:
    """Computes the 42-element unidirectional feature vector per UniFlow."""

    def __init__(self, entropy_window_sec: float = 5.0):
        self.entropy_window_sec = entropy_window_sec
        self.window_events: Deque[Tuple[float, str, str, int]] = deque()
        self.periodicity = PeriodicityDetector()

    def observe_for_window(self, ts: float, src_ip: str, dst_ip: str, dst_port: int) -> None:
        self.window_events.append((ts, src_ip, dst_ip, dst_port))
        cutoff = ts - self.entropy_window_sec
        while self.window_events and self.window_events[0][0] < cutoff:
            self.window_events.popleft()

    def window_entropies(self, target_dst_ip: str, target_src_ip: str) -> Tuple[float, float, float]:
        src_counts: Counter = Counter()
        dst_port_counts: Counter = Counter()
        ports_by_src: set = set()
        total_by_src = 0
        for _, s_ip, d_ip, d_port in self.window_events:
            if d_ip == target_dst_ip:
                src_counts[s_ip] += 1
            dst_port_counts[d_port] += 1
            if s_ip == target_src_ip:
                ports_by_src.add(d_port)
                total_by_src += 1

        src_ent = shannon_entropy_counter(src_counts)
        dst_ent = shannon_entropy_counter(dst_port_counts)
        fan_out = (len(ports_by_src) / max(1, total_by_src)) if total_by_src > 0 else 0.0
        return src_ent, dst_ent, fan_out

    def extract(self, flow: UniFlow) -> Dict[str, float]:
        src_ip, _, dst_ip, dst_port, proto = flow.key
        for ts in flow.timestamps:
            self.observe_for_window(ts, src_ip, dst_ip, dst_port)

        duration = max(1e-4, flow.last_ts - flow.start_ts)
        pkt_count = max(1, len(flow.packet_lengths))
        sizes = np.array(flow.packet_lengths, dtype=np.float64)
        byte_count = float(np.sum(sizes))

        pps = pkt_count / duration
        bps = byte_count / duration

        timestamps = np.sort(np.array(flow.timestamps, dtype=np.float64))
        iats = np.diff(timestamps) if len(timestamps) > 1 else np.array([0.0], dtype=np.float64)
        iat_mean = float(np.mean(iats))
        iat_std = float(np.std(iats))
        iat_cv = (iat_std / iat_mean) if iat_mean > 1e-9 else 0.0

        src_ent, dst_ent, fan_out = self.window_entropies(dst_ip, src_ip)
        periodicity = self.periodicity.record_and_score(src_ip, dst_ip, dst_port, flow.start_ts)

        is_dns = 1.0 if (proto == 17 and dst_port == 53) or bool(flow.dns_queries) else 0.0
        if flow.dns_queries:
            q = flow.dns_queries[-1].lower()
            q_label = q.split(".")[0] if "." in q else q
            dns_len = float(len(q))
            dns_ent = string_shannon_entropy(q_label)
            dns_depth = float(q.count(".") + 1)
            vowels = sum(1 for c in q_label if c in "aeiou")
            digits = sum(1 for c in q_label if c.isdigit())
            denom = max(1, len(q_label))
            dns_vowel = vowels / denom
            dns_digit = digits / denom
            dns_rtype = float(flow.dns_qtype or 1)
        else:
            dns_len = 0.0
            dns_ent = 0.0
            dns_depth = 0.0
            dns_vowel = 0.0
            dns_digit = 0.0
            dns_rtype = 0.0

        return {
            "proto_num": float(proto),
            "dst_port": float(dst_port),
            "flow_duration": float(duration),
            "packet_count": float(pkt_count),
            "byte_count": float(byte_count),
            "packets_per_sec": float(pps),
            "bytes_per_sec": float(bps),
            "pkt_size_min": float(np.min(sizes)),
            "pkt_size_max": float(np.max(sizes)),
            "pkt_size_mean": float(np.mean(sizes)),
            "pkt_size_std": float(np.std(sizes)),
            "pkt_size_skew": float(_safe_skew(sizes)),
            "iat_min": float(np.min(iats)),
            "iat_max": float(np.max(iats)),
            "iat_mean": float(iat_mean),
            "iat_std": float(iat_std),
            "iat_skew": float(_safe_skew(iats)),
            "iat_coeff_variation": float(iat_cv),
            "syn_count": float(flow.syn_count),
            "fin_count": float(flow.fin_count),
            "rst_count": float(flow.rst_count),
            "psh_count": float(flow.psh_count),
            "ack_count": float(flow.ack_count),
            "syn_ratio": float(flow.syn_count / pkt_count),
            "psh_ratio": float(flow.psh_count / pkt_count),
            "rst_ratio": float(flow.rst_count / pkt_count),
            "src_ip_entropy": float(src_ent),
            "dst_port_entropy": float(dst_ent),
            "is_dns": is_dns,
            "dns_query_length": dns_len,
            "dns_query_entropy": dns_ent,
            "dns_subdomain_depth": dns_depth,
            "dns_vowel_ratio": dns_vowel,
            "dns_digit_ratio": dns_digit,
            "dns_record_type": dns_rtype,
            "is_tls_handshake": float(flow.is_tls_handshake),
            "tls_cipher_suites_cnt": float(flow.tls_cipher_suites_cnt),
            "tls_extensions_cnt": float(flow.tls_extensions_cnt),
            "tls_has_sni": float(flow.tls_has_sni),
            "ja3_is_known_malicious": float(flow.ja3_is_known_malicious),
            "periodicity_autocorr": float(periodicity),
            "fan_out_ratio": float(fan_out),
        }

    @staticmethod
    def to_vector(feat_dict: Dict[str, float]) -> np.ndarray:
        return np.array([feat_dict[name] for name in FEATURE_NAMES], dtype=np.float64)

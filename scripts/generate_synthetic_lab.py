"""
generate_synthetic_lab.py
Generates clean, leakage-free synthetic unidirectional IP flows (42 features)
and deterministic binary libpcap test files across all 8 SIH26145 scenarios.
"""

import os
import sys
import random
import string
import numpy as np
import pandas as pd

sys.path.insert(0, os.getcwd())

from backend.engine.feature_extractor import FEATURE_NAMES
from backend.engine.pcap_reader import PacketMeta, write_pcap


def _random_label(rng: random.Random, length: int, digits_prob: float = 0.25) -> str:
    chars = []
    for _ in range(length):
        if rng.random() < digits_prob:
            chars.append(rng.choice(string.digits))
        else:
            chars.append(rng.choice("bcdfghjklmnpqrstvwxz" if rng.random() < 0.7 else "aeiou"))
    return "".join(chars)


def generate_pcap_scenarios(out_dir: str = "data/pcaps", seed: int = 42) -> None:
    os.makedirs(out_dir, exist_ok=True)
    rng = random.Random(seed)
    base_ts = 1764700000.0

    # 0. Baseline PCAP (12 realistic multi-packet flows with jittered timing)
    baseline_pkts = []
    for f_idx in range(12):
        src = f"10.24.{rng.randint(1, 20)}.{rng.randint(10, 220)}"
        sport = rng.randint(40000, 60000)
        t_start = base_ts + f_idx * 0.35
        t_cur = t_start
        for p in range(10):
            t_cur += rng.uniform(0.05, 0.35)
            baseline_pkts.append(
                PacketMeta(
                    timestamp=t_cur,
                    length=rng.randint(220, 1280),
                    src_ip=src,
                    dst_ip="10.24.0.12",
                    src_port=sport,
                    dst_port=443,
                    proto=6,
                    tcp_flags=0x02 if p == 0 else (0x18 if p % 3 else 0x10),
                    is_tls_client_hello=(p == 0),
                    tls_cipher_count=12,
                    tls_ext_count=9,
                    tls_has_sni=True,
                )
            )
    write_pcap(os.path.join(out_dir, "scenario_0_baseline.pcap"), baseline_pkts)

    # 1. SYN Flood PCAP
    syn_pkts = []
    for i in range(250):
        syn_pkts.append(
            PacketMeta(
                timestamp=base_ts + i * 0.001,
                length=64,
                src_ip="198.51.100.19",
                dst_ip="10.24.0.12",
                src_port=49201,
                dst_port=443,
                proto=6,
                tcp_flags=0x02,
            )
        )
    write_pcap(os.path.join(out_dir, "scenario_1_syn_flood.pcap"), syn_pkts)

    # 2. C2 Beacon PCAP (10 periodic flows @ 60s +/- 0.8s jitter)
    c2_pkts = []
    for k in range(10):
        t_flow = base_ts + k * 60.0 + rng.uniform(-0.8, 0.8)
        for p in range(3):
            c2_pkts.append(
                PacketMeta(
                    timestamp=t_flow + p * 0.05,
                    length=rng.randint(140, 210),
                    src_ip="10.8.0.143",
                    dst_ip="203.0.113.88",
                    src_port=60114,
                    dst_port=8443,
                    proto=6,
                    tcp_flags=0x18,
                )
            )
    write_pcap(os.path.join(out_dir, "scenario_2_c2_beacon.pcap"), c2_pkts)

    # 3. DNS Tunnel PCAP
    dns_pkts = []
    for i in range(40):
        payload_lbl = _random_label(rng, 48, digits_prob=0.35) + "." + _random_label(rng, 22) + ".tunnel.example"
        dns_pkts.append(
            PacketMeta(
                timestamp=base_ts + i * 0.12,
                length=190,
                src_ip="10.24.18.7",
                dst_ip="10.24.0.53",
                src_port=53012,
                dst_port=53,
                proto=17,
                dns_query=payload_lbl,
                dns_qtype=16,
            )
        )
    write_pcap(os.path.join(out_dir, "scenario_3_dns_tunnel.pcap"), dns_pkts)

    # 4. Slowloris (Slow Drip Attack) PCAP
    slow_pkts = []
    for i in range(18):
        slow_pkts.append(
            PacketMeta(
                timestamp=base_ts + i * 3.2,
                length=88,
                src_ip="192.0.2.44",
                dst_ip="10.24.0.12",
                src_port=44321,
                dst_port=80,
                proto=6,
                tcp_flags=0x02 if i < 8 else 0x18,
            )
        )
    write_pcap(os.path.join(out_dir, "scenario_4_slowloris.pcap"), slow_pkts)

    # 5. Port Scan PCAP
    scan_pkts = []
    for i, port in enumerate(range(20, 100)):
        scan_pkts.append(
            PacketMeta(
                timestamp=base_ts + i * 0.004,
                length=60,
                src_ip="172.18.4.22",
                dst_ip="10.24.0.12",
                src_port=58902,
                dst_port=port,
                proto=6,
                tcp_flags=0x02,
            )
        )
    write_pcap(os.path.join(out_dir, "scenario_5_port_scan.pcap"), scan_pkts)

    # 6. DGA Domains (Random Domains) PCAP
    dga_pkts = []
    for i in range(32):
        dga_domain = _random_label(rng, 26, digits_prob=0.3) + ".net"
        dga_pkts.append(
            PacketMeta(
                timestamp=base_ts + i * 0.15,
                length=96,
                src_ip="10.24.18.7",
                dst_ip="10.24.0.53",
                src_port=55101,
                dst_port=53,
                proto=17,
                dns_query=dga_domain,
                dns_qtype=1,
            )
        )
    write_pcap(os.path.join(out_dir, "scenario_6_dga_lookup.pcap"), dga_pkts)

    # 7. Data Spike (Exfiltration Staging: 32s sustained 1420B burst)
    exfil_pkts = []
    for i in range(180):
        exfil_pkts.append(
            PacketMeta(
                timestamp=base_ts + i * 0.18,
                length=1420,
                src_ip="10.24.18.7",
                dst_ip="198.51.100.19",
                src_port=61020,
                dst_port=443,
                proto=6,
                tcp_flags=0x18,
            )
        )
    write_pcap(os.path.join(out_dir, "scenario_7_exfiltration.pcap"), exfil_pkts)

    # Combined overall PCAP containing all 8 scenarios spaced cleanly apart
    combined_groups = [
        baseline_pkts,
        syn_pkts,
        c2_pkts,
        dns_pkts,
        slow_pkts,
        scan_pkts,
        dga_pkts,
        exfil_pkts,
    ]
    combined_pkts = []
    cursor = base_ts
    for grp in combined_groups:
        if not grp:
            continue
        t0 = min(p.timestamp for p in grp)
        t1 = max(p.timestamp for p in grp)
        shift = cursor - t0
        for p in grp:
            combined_pkts.append(
                PacketMeta(
                    timestamp=p.timestamp + shift,
                    length=p.length,
                    src_ip=p.src_ip,
                    dst_ip=p.dst_ip,
                    src_port=p.src_port,
                    dst_port=p.dst_port,
                    proto=p.proto,
                    tcp_flags=p.tcp_flags,
                    dns_query=p.dns_query,
                    dns_qtype=p.dns_qtype,
                    is_tls_client_hello=p.is_tls_client_hello,
                    tls_cipher_count=p.tls_cipher_count,
                    tls_ext_count=p.tls_ext_count,
                    tls_has_sni=p.tls_has_sni,
                    ja3_malicious=p.ja3_malicious,
                )
            )
        cursor += (t1 - t0) + 70.0
    combined_pkts.sort(key=lambda p: p.timestamp)
    write_pcap(os.path.join(out_dir, "all_scenarios_combined.pcap"), combined_pkts)


def generate_flow_dataset(out_csv: str = "data/synthetic_flows.csv", n_per_attack: int = 450, n_baseline: int = 3600, seed: int = 42) -> pd.DataFrame:
    os.makedirs(os.path.dirname(out_csv), exist_ok=True)
    np_rng = np.random.default_rng(seed)

    rows = []

    def emit(label: int, n: int, template_fn):
        for _ in range(n):
            feat = template_fn(np_rng)
            feat["label"] = label
            rows.append(feat)

    def make_base(rng):
        dur = float(rng.uniform(0.3, 18.0))
        pkts = int(rng.integers(5, 85))
        mean_sz = float(rng.uniform(180, 1100))
        std_sz = float(rng.uniform(40, 280))
        iat_m = dur / max(1, pkts - 1)
        iat_s = float(iat_m * rng.uniform(0.45, 1.3))
        syn_c = int(rng.integers(0, 2))
        ack_c = max(0, pkts - syn_c)
        psh_c = int(pkts * rng.uniform(0.15, 0.55))
        return {
            "proto_num": float(rng.choice([6, 6, 6, 17])),
            "dst_port": float(rng.choice([443, 443, 80, 53, 22])),
            "flow_duration": dur,
            "packet_count": float(pkts),
            "byte_count": float(pkts * mean_sz),
            "packets_per_sec": pkts / dur,
            "bytes_per_sec": (pkts * mean_sz) / dur,
            "pkt_size_min": max(48.0, mean_sz - 1.5 * std_sz),
            "pkt_size_max": min(1500.0, mean_sz + 1.8 * std_sz),
            "pkt_size_mean": mean_sz,
            "pkt_size_std": std_sz,
            "pkt_size_skew": float(rng.normal(0.1, 0.4)),
            "iat_min": max(1e-4, iat_m * 0.1),
            "iat_max": iat_m * 2.8,
            "iat_mean": iat_m,
            "iat_std": iat_s,
            "iat_skew": float(rng.normal(0.5, 0.6)),
            "iat_coeff_variation": iat_s / max(1e-6, iat_m),
            "syn_count": float(syn_c),
            "fin_count": float(rng.integers(0, 2)),
            "rst_count": 0.0,
            "psh_count": float(psh_c),
            "ack_count": float(ack_c),
            "syn_ratio": syn_c / pkts,
            "psh_ratio": psh_c / pkts,
            "rst_ratio": 0.0,
            "src_ip_entropy": float(rng.uniform(2.8, 4.2)),
            "dst_port_entropy": float(rng.uniform(1.1, 2.7)),
            "is_dns": 0.0,
            "dns_query_length": 0.0,
            "dns_query_entropy": 0.0,
            "dns_subdomain_depth": 0.0,
            "dns_vowel_ratio": 0.0,
            "dns_digit_ratio": 0.0,
            "dns_record_type": 0.0,
            "is_tls_handshake": float(rng.choice([0, 1])),
            "tls_cipher_suites_cnt": float(rng.integers(8, 20)),
            "tls_extensions_cnt": float(rng.integers(6, 14)),
            "tls_has_sni": 1.0,
            "ja3_is_known_malicious": 0.0,
            "periodicity_autocorr": float(rng.uniform(0.02, 0.25)),
            "fan_out_ratio": float(rng.uniform(0.02, 0.18)),
        }

    # 0. Baseline
    emit(0, n_baseline, make_base)

    # 1. SYN Flood
    def make_syn(rng):
        f = make_base(rng)
        dur = float(rng.uniform(0.1, 1.5))
        pkts = int(rng.integers(400, 4500))
        f.update({
            "proto_num": 6.0, "dst_port": float(rng.choice([80, 443])),
            "flow_duration": dur, "packet_count": float(pkts), "byte_count": float(pkts * 64),
            "packets_per_sec": pkts / dur, "bytes_per_sec": (pkts * 64) / dur,
            "pkt_size_min": 60.0, "pkt_size_max": 74.0, "pkt_size_mean": 64.0, "pkt_size_std": 2.1,
            "syn_count": float(pkts), "ack_count": 0.0, "psh_count": 0.0,
            "syn_ratio": float(rng.uniform(0.93, 1.0)), "psh_ratio": 0.0,
            "src_ip_entropy": float(rng.uniform(0.05, 0.75)),
            "dst_port_entropy": float(rng.uniform(0.05, 0.45)),
            "is_tls_handshake": 0.0,
        })
        return f
    emit(1, n_per_attack, make_syn)

    # 2. C2 Beacon
    def make_c2(rng):
        f = make_base(rng)
        f.update({
            "proto_num": 6.0, "dst_port": float(rng.choice([443, 8443])),
            "flow_duration": float(rng.uniform(35.0, 60.0)),
            "packet_count": float(rng.integers(4, 18)),
            "pkt_size_mean": float(rng.uniform(110, 240)), "pkt_size_std": float(rng.uniform(5, 22)),
            "iat_coeff_variation": float(rng.uniform(0.01, 0.09)),
            "periodicity_autocorr": float(rng.uniform(0.76, 0.98)),
        })
        return f
    emit(2, n_per_attack, make_c2)

    # 3. DNS Tunnel
    def make_dns_tun(rng):
        f = make_base(rng)
        f.update({
            "proto_num": 17.0, "dst_port": 53.0, "is_dns": 1.0,
            "dns_query_length": float(rng.integers(72, 210)),
            "dns_query_entropy": float(rng.uniform(3.92, 4.75)),
            "dns_subdomain_depth": float(rng.integers(4, 8)),
            "dns_vowel_ratio": float(rng.uniform(0.08, 0.22)),
            "dns_digit_ratio": float(rng.uniform(0.22, 0.48)),
            "dns_record_type": 16.0,
            "is_tls_handshake": 0.0,
        })
        return f
    emit(3, n_per_attack, make_dns_tun)

    # 4. Slowloris
    def make_slowloris(rng):
        f = make_base(rng)
        dur = float(rng.uniform(42.0, 60.0))
        pkts = int(rng.integers(6, 22))
        f.update({
            "proto_num": 6.0, "dst_port": 80.0, "flow_duration": dur,
            "packet_count": float(pkts), "packets_per_sec": pkts / dur,
            "bytes_per_sec": (pkts * 95.0) / dur, "pkt_size_mean": float(rng.uniform(68, 120)),
            "syn_ratio": float(rng.uniform(0.32, 0.65)),
            "iat_mean": dur / max(1, pkts - 1),
            "iat_coeff_variation": float(rng.uniform(0.15, 0.35)),
            "is_tls_handshake": 0.0,
        })
        return f
    emit(4, n_per_attack, make_slowloris)

    # 5. Port Sweep
    def make_scan(rng):
        f = make_base(rng)
        pkts = int(rng.integers(4, 24))
        f.update({
            "proto_num": 6.0, "flow_duration": float(rng.uniform(0.02, 0.35)),
            "packet_count": float(pkts), "pkt_size_mean": 60.0, "pkt_size_std": 1.0,
            "syn_ratio": float(rng.uniform(0.88, 1.0)),
            "src_ip_entropy": float(rng.uniform(0.8, 2.3)),
            "dst_port_entropy": float(rng.uniform(4.1, 6.2)),
            "fan_out_ratio": float(rng.uniform(0.65, 1.0)),
            "is_tls_handshake": 0.0,
        })
        return f
    emit(5, n_per_attack, make_scan)

    # 6. DGA Lookups
    def make_dga(rng):
        f = make_base(rng)
        f.update({
            "proto_num": 17.0, "dst_port": 53.0, "is_dns": 1.0,
            "dns_query_length": float(rng.integers(24, 52)),
            "dns_query_entropy": float(rng.uniform(3.68, 4.38)),
            "dns_subdomain_depth": float(rng.integers(2, 4)),
            "dns_vowel_ratio": float(rng.uniform(0.05, 0.24)),
            "dns_digit_ratio": float(rng.uniform(0.18, 0.42)),
            "dns_record_type": 1.0,
            "is_tls_handshake": 0.0,
        })
        return f
    emit(6, n_per_attack, make_dga)

    # 7. Exfiltration Staging Burst
    def make_exfil(rng):
        f = make_base(rng)
        dur = float(rng.uniform(25.0, 58.0))
        pkts = int(rng.integers(2800, 9000))
        mean_sz = float(rng.uniform(1280, 1460))
        f.update({
            "proto_num": 6.0, "dst_port": 443.0,
            "flow_duration": dur, "packet_count": float(pkts),
            "byte_count": float(pkts * mean_sz),
            "packets_per_sec": pkts / dur,
            "bytes_per_sec": (pkts * mean_sz) / dur,
            "pkt_size_mean": mean_sz, "pkt_size_std": float(rng.uniform(18, 55)),
            "syn_ratio": float(rng.uniform(0.005, 0.04)),
            "psh_ratio": float(rng.uniform(0.62, 0.92)),
            "src_ip_entropy": float(rng.uniform(0.6, 1.6)),
        })
        return f
    emit(7, n_per_attack, make_exfil)

    df = pd.DataFrame(rows)
    df = df[FEATURE_NAMES + ["label"]].sample(frac=1.0, random_state=seed).reset_index(drop=True)
    df.to_csv(out_csv, index=False)
    print(f"Generated {len(df)} leakage-free unidirectional flows -> {out_csv}")
    return df


if __name__ == "__main__":
    generate_pcap_scenarios()
    generate_flow_dataset()

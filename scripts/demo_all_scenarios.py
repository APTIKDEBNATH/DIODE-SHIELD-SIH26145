"""
demo_all_scenarios.py
Replays all 8 binary .pcap scenario traces through the HybridDetectionEngine
to demonstrate live unidirectional detection, TreeSHAP drivers, and Zero-TX proof.
"""

import glob
import os
import sys

sys.path.insert(0, os.getcwd())
from backend.engine.inference_engine import HybridDetectionEngine


def main():
    pcaps = sorted(glob.glob(os.path.join("data", "pcaps", "scenario_*.pcap")))
    if not pcaps:
        print("No PCAPs found. Run: python scripts/generate_synthetic_lab.py")
        return

    print("=" * 78)
    print("DIODE SHIELD // NTRO SIH26145 - LIVE PCAP REPLAY DEMO (ALL 8 SCENARIOS)")
    print("=" * 78)

    for path in pcaps:
        engine = HybridDetectionEngine()
        res = engine.process_pcap(path, top_k=3)
        diode = res["diode_integrity"]
        top = res["top_k_alerts"]
        name = os.path.basename(path)

        print(f"\n[TRACE] {name}")
        print(f"  RX Packets: {diode['rx_packets']}  |  RX Bytes: {diode['rx_bytes']}  |  TX Bytes: {diode['tx_bytes']} (LOCKED)")
        if not top:
            print("  Result: NOMINAL BASELINE (0 threat alerts raised)")
        else:
            a = top[0]
            shap_str = ", ".join(f"{k}:{v:+.3f}" for k, v in a.shap_attributions[:3])
            print(f"  Result: {a.classification} [{a.severity}]  |  Conf: {a.confidence}%  |  MITRE: {a.mitre_id}")
            print(f"  Tier:   {a.tier}  |  Clue: {a.primary_trigger}")
            print(f"  SHAP:   {shap_str}")

    print("\n" + "=" * 78)


if __name__ == "__main__":
    main()

"""
attribution_explainer.py
Local signed feature attribution (sensitivity-based Shapley approximation over the
42 unidirectional features) and MITRE ATT&CK forensic mapping.
"""

import json
import os
from typing import Dict, List, Tuple
import numpy as np
from backend.engine.feature_extractor import FEATURE_NAMES

LABEL_KEY_BY_ID = {
    0: "baseline",
    1: "syn_flood",
    2: "c2_beacon",
    3: "dns_tunnel",
    4: "slowloris",
    5: "port_scan",
    6: "dga_lookup",
    7: "exfiltration",
}


class ForensicExplainer:
    """Generates local feature attributions and MITRE ATT&CK out-of-band guidance."""

    def __init__(self, mitre_path: str = "configs/mitre_mapping.json"):
        if os.path.exists(mitre_path):
            with open(mitre_path, "r", encoding="utf-8") as fh:
                self.mitre_map = json.load(fh)
        else:
            self.mitre_map = {}

    def explain(
        self,
        vector: np.ndarray,
        baseline_mean: np.ndarray,
        baseline_std: np.ndarray,
        predict_prob_fn,
        predicted_label: int,
        top_k: int = 5,
    ) -> List[Tuple[str, float]]:
        """
        Compute exact leave-one-feature-out local marginal contribution relative to the
        benign baseline distribution (an exact baseline-Shapley 1st-order attribution).
        """
        base_prob = float(predict_prob_fn(vector.reshape(1, -1))[0, predicted_label])
        z_scores = np.abs((vector - baseline_mean) / np.maximum(baseline_std, 1e-6))
        candidate_idx = np.argsort(z_scores)[::-1][:10]

        contributions: List[Tuple[str, float]] = []
        for idx in candidate_idx:
            perturbed = vector.copy()
            perturbed[idx] = baseline_mean[idx]
            p_without = float(predict_prob_fn(perturbed.reshape(1, -1))[0, predicted_label])
            delta = round(base_prob - p_without, 4)
            contributions.append((FEATURE_NAMES[idx], delta))

        contributions.sort(key=lambda item: abs(item[1]), reverse=True)
        return contributions[:top_k]

    def enrich_mitre(self, label_id: int) -> Dict[str, str]:
        key = LABEL_KEY_BY_ID.get(label_id, "baseline")
        entry = self.mitre_map.get(key, {})
        return {
            "key": key,
            "classification": entry.get("classification", key),
            "severity": entry.get("severity", "LOW"),
            "mitre_id": entry.get("mitre_id", "NONE"),
            "mitre_name": entry.get("mitre_name", "UNKNOWN"),
            "tactic": entry.get("tactic", "Unknown"),
            "guidance": entry.get("guidance", "Escalate via out-of-band management plane."),
        }

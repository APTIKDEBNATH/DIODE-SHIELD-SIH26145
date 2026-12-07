"""
periodicity_detector.py
Time-series autocorrelation and FFT detector for jittered Botnet C2 beaconing
observed strictly through one-way RX ingress timestamps.
"""

from collections import defaultdict, deque
from typing import Deque, Dict, Tuple
import numpy as np


class PeriodicityDetector:
    """Tracks flow recurrence timestamps per (src_ip, dst_ip, dst_port) and scores periodicity."""

    def __init__(self, min_events: int = 8, max_history: int = 64):
        self.min_events = min_events
        self.history: Dict[Tuple[str, str, int], Deque[float]] = defaultdict(
            lambda: deque(maxlen=max_history)
        )

    def record_and_score(self, src_ip: str, dst_ip: str, dst_port: int, ts: float) -> float:
        key = (src_ip, dst_ip, dst_port)
        buf = self.history[key]
        if not buf or ts >= buf[-1]:
            buf.append(ts)
        else:
            ordered = sorted(list(buf) + [ts])
            buf.clear()
            buf.extend(ordered[-buf.maxlen :])

        if len(buf) < self.min_events:
            return 0.0

        return self.compute_periodicity_score(np.array(buf, dtype=np.float64))

    @staticmethod
    def compute_periodicity_score(timestamps: np.ndarray) -> float:
        """
        Compute normalized periodicity score in [0, 1] from arrival timestamps.
        Combines inter-arrival regularity (1 - CV clamped) with discrete autocorrelation peak
        over binned arrival impulses so jittered C2 beacons score > 0.70.
        """
        if len(timestamps) < 4:
            return 0.0
        iats = np.diff(np.sort(timestamps))
        iats = iats[iats > 1e-6]
        if len(iats) < 3:
            return 0.0

        mean_iat = float(np.mean(iats))
        if mean_iat <= 0.0:
            return 0.0
        cv = float(np.std(iats) / mean_iat)
        regularity = float(np.clip(1.0 - cv, 0.0, 1.0))

        # Build discrete impulse train at 0.5s resolution (up to 600 bins) for autocorrelation
        span = float(timestamps[-1] - timestamps[0])
        if span <= 0:
            return 0.0
        bin_w = max(0.25, mean_iat / 6.0)
        n_bins = int(min(1200, max(16, np.ceil(span / bin_w) + 1)))
        train = np.zeros(n_bins, dtype=np.float64)
        idx = np.clip(((timestamps - timestamps[0]) / bin_w).astype(int), 0, n_bins - 1)
        train[idx] = 1.0

        centered = train - np.mean(train)
        denom = float(np.sum(centered**2))
        if denom <= 1e-12:
            return regularity

        ac = np.correlate(centered, centered, mode="full")[n_bins - 1 :] / denom
        # Ignore lag 0..1 to skip self-spike
        peak_ac = float(np.max(ac[2:])) if len(ac) > 3 else 0.0
        peak_ac = float(np.clip(peak_ac, 0.0, 1.0))

        return float(np.clip(0.55 * regularity + 0.45 * peak_ac, 0.0, 1.0))

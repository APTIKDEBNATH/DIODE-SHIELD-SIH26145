"""
diode_guard.py
Enforces and verifies the Zero-Return-Path hardware constraint on the RX monitoring enclave.
"""

from dataclasses import dataclass, field
import os
import time


class DiodeViolationError(RuntimeError):
    """Raised if any component attempts an outbound transmission across the ingest boundary."""


@dataclass
class DiodeGuard:
    """Tracks RX ingest integrity and enforces strict TX == 0 bytes across the enclave boundary."""

    interface_name: str = "rx-enclave0"
    rx_packets: int = 0
    rx_bytes: int = 0
    tx_packets: int = 0
    tx_bytes: int = 0
    started_at: float = field(default_factory=time.time)

    def record_rx(self, packet_length: int) -> None:
        if packet_length < 0:
            raise ValueError("Packet length cannot be negative")
        self.rx_packets += 1
        self.rx_bytes += packet_length

    def assert_zero_tx(self) -> None:
        """Verify that zero bytes have been emitted on the ingest boundary."""
        if self.tx_bytes != 0 or self.tx_packets != 0:
            raise DiodeViolationError(
                f"Hardware diode violation on {self.interface_name}: "
                f"tx_packets={self.tx_packets}, tx_bytes={self.tx_bytes}"
            )

    def block_outbound(self, target: str = "") -> None:
        """Explicit guard hook rejecting any active probing, TCP RST, or inline drop attempts."""
        raise DiodeViolationError(
            f"Outbound action blocked ({target}). DIODE-SHIELD operates strictly in passive RX mode."
        )

    def audit_linux_sysfs(self, sysfs_root: str = "/sys/class/net") -> dict:
        """Read OS interface TX counters when running on Linux; safely reports simulated/NA on Windows."""
        tx_path = os.path.join(sysfs_root, self.interface_name, "statistics", "tx_bytes")
        if os.path.exists(tx_path):
            with open(tx_path, "r", encoding="utf-8") as fh:
                os_tx = int(fh.read().strip())
            if os_tx > 0:
                self.tx_bytes = os_tx
                self.assert_zero_tx()
            return {"os_verified": True, "tx_bytes": os_tx}
        return {"os_verified": False, "tx_bytes": self.tx_bytes}

    def snapshot(self) -> dict:
        self.assert_zero_tx()
        return {
            "interface": self.interface_name,
            "rx_packets": self.rx_packets,
            "rx_bytes": self.rx_bytes,
            "tx_packets": self.tx_packets,
            "tx_bytes": self.tx_bytes,
            "zero_tx_verified": self.tx_bytes == 0,
        }

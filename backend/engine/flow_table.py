"""
flow_table.py
Unidirectional 5-tuple flow aggregator with active/inactive timeout eviction.
Zero bidirectional handshake state assumptions.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from backend.engine.pcap_reader import PacketMeta

FiveTuple = Tuple[str, int, str, int, int]


@dataclass
class UniFlow:
    """Strictly forward-direction flow record observed on RX side of a data diode."""

    key: FiveTuple
    start_ts: float
    last_ts: float
    packet_lengths: List[int] = field(default_factory=list)
    timestamps: List[float] = field(default_factory=list)
    syn_count: int = 0
    fin_count: int = 0
    rst_count: int = 0
    psh_count: int = 0
    ack_count: int = 0
    dns_queries: List[str] = field(default_factory=list)
    dns_qtype: int = 0
    is_tls_handshake: int = 0
    tls_cipher_suites_cnt: int = 0
    tls_extensions_cnt: int = 0
    tls_has_sni: int = 0
    ja3_is_known_malicious: int = 0

    def add_packet(self, pkt: PacketMeta) -> None:
        self.last_ts = max(self.last_ts, pkt.timestamp)
        self.packet_lengths.append(pkt.length)
        self.timestamps.append(pkt.timestamp)
        if pkt.proto == 6:
            if pkt.tcp_flags & 0x02:
                self.syn_count += 1
            if pkt.tcp_flags & 0x01:
                self.fin_count += 1
            if pkt.tcp_flags & 0x04:
                self.rst_count += 1
            if pkt.tcp_flags & 0x08:
                self.psh_count += 1
            if pkt.tcp_flags & 0x10:
                self.ack_count += 1
        if pkt.dns_query:
            self.dns_queries.append(pkt.dns_query)
            self.dns_qtype = pkt.dns_qtype or self.dns_qtype
        if pkt.is_tls_client_hello:
            self.is_tls_handshake = 1
            self.tls_cipher_suites_cnt = max(self.tls_cipher_suites_cnt, pkt.tls_cipher_count)
            self.tls_extensions_cnt = max(self.tls_extensions_cnt, pkt.tls_ext_count)
            self.tls_has_sni = max(self.tls_has_sni, int(pkt.tls_has_sni))
        if pkt.ja3_malicious:
            self.ja3_is_known_malicious = 1


class UnidirectionalFlowTable:
    """Maintains active unidirectional flows and emits completed flows upon timeout."""

    def __init__(self, inactive_timeout: float = 15.0, active_timeout: float = 60.0, max_flows: int = 100_000):
        self.inactive_timeout = inactive_timeout
        self.active_timeout = active_timeout
        self.max_flows = max_flows
        self.flows: Dict[FiveTuple, UniFlow] = {}

    def ingest_packet(self, pkt: PacketMeta) -> List[UniFlow]:
        key: FiveTuple = (pkt.src_ip, pkt.src_port, pkt.dst_ip, pkt.dst_port, pkt.proto)
        expired: List[UniFlow] = []

        existing = self.flows.get(key)
        if existing is not None:
            if (pkt.timestamp - existing.last_ts) > self.inactive_timeout or (
                pkt.timestamp - existing.start_ts
            ) > self.active_timeout:
                expired.append(self.flows.pop(key))
                existing = None

        if existing is None:
            if len(self.flows) >= self.max_flows:
                oldest_key = min(self.flows, key=lambda k: self.flows[k].last_ts)
                expired.append(self.flows.pop(oldest_key))
            existing = UniFlow(key=key, start_ts=pkt.timestamp, last_ts=pkt.timestamp)
            self.flows[key] = existing

        existing.add_packet(pkt)
        return expired

    def expire_idle(self, current_ts: float) -> List[UniFlow]:
        expired: List[UniFlow] = []
        to_remove = [
            k
            for k, f in self.flows.items()
            if (current_ts - f.last_ts) > self.inactive_timeout
            or (current_ts - f.start_ts) > self.active_timeout
        ]
        for k in to_remove:
            expired.append(self.flows.pop(k))
        return expired

    def flush_all(self) -> List[UniFlow]:
        all_flows = list(self.flows.values())
        self.flows.clear()
        return all_flows

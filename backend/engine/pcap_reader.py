"""
pcap_reader.py
Zero-dependency pure-Python libpcap reader, writer, and read-only L2-L4/DNS/TLS metadata decoder.
Strictly parses header metadata without payload decryption or reverse-path assumptions.
"""

from dataclasses import dataclass, field
import socket
import struct
from typing import Iterator, Optional

PCAP_GLOBAL_MAGIC_LE = 0xA1B2C3D4
PCAP_GLOBAL_MAGIC_BE = 0xD4C3B2A1
PCAP_LINKTYPE_ETHERNET = 1


@dataclass
class PacketMeta:
    """Metadata-only unidirectional packet record."""

    timestamp: float
    length: int
    src_ip: str
    dst_ip: str
    src_port: int
    dst_port: int
    proto: int  # 6=TCP, 17=UDP, 1=ICMP
    tcp_flags: int = 0  # FIN=1, SYN=2, RST=4, PSH=8, ACK=16
    dns_query: Optional[str] = None
    dns_qtype: int = 0
    is_tls_client_hello: bool = False
    tls_cipher_count: int = 0
    tls_ext_count: int = 0
    tls_has_sni: bool = False
    ja3_malicious: int = 0


def _parse_dns_name(buf: bytes, offset: int) -> tuple[str, int]:
    labels = []
    pos = offset
    jumped = False
    orig_next = offset
    visited = 0
    while pos < len(buf) and visited < 64:
        visited += 1
        length = buf[pos]
        if length == 0:
            if not jumped:
                orig_next = pos + 1
            break
        if (length & 0xC0) == 0xC0:
            if pos + 1 >= len(buf):
                break
            ptr = ((length & 0x3F) << 8) | buf[pos + 1]
            if not jumped:
                orig_next = pos + 2
            jumped = True
            pos = ptr
            continue
        pos += 1
        end = min(len(buf), pos + length)
        labels.append(buf[pos:end].decode("ascii", errors="replace"))
        pos = end
        if not jumped:
            orig_next = pos
    return ".".join(labels), orig_next


def _parse_tls_client_hello(payload: bytes) -> tuple[bool, int, int, bool]:
    # Record header: ContentType=22 (Handshake), Version (2B), Length (2B)
    if len(payload) < 43 or payload[0] != 22 or payload[5] != 1:
        return False, 0, 0, False
    pos = 9 + 2 + 32  # Handshake header (4B) + ClientVersion (2B) + Random (32B)
    if pos >= len(payload):
        return True, 0, 0, False
    sid_len = payload[pos]
    pos += 1 + sid_len
    if pos + 2 > len(payload):
        return True, 0, 0, False
    cipher_len = struct.unpack("!H", payload[pos : pos + 2])[0]
    cipher_count = cipher_len // 2
    pos += 2 + cipher_len
    if pos + 1 > len(payload):
        return True, cipher_count, 0, False
    comp_len = payload[pos]
    pos += 1 + comp_len
    if pos + 2 > len(payload):
        return True, cipher_count, 0, False
    ext_total_len = struct.unpack("!H", payload[pos : pos + 2])[0]
    pos += 2
    ext_end = min(len(payload), pos + ext_total_len)
    ext_count = 0
    has_sni = False
    while pos + 4 <= ext_end:
        ext_type, ext_len = struct.unpack("!HH", payload[pos : pos + 4])
        ext_count += 1
        if ext_type == 0:
            has_sni = True
        pos += 4 + ext_len
    return True, cipher_count, ext_count, has_sni


def decode_ethernet_frame(frame: bytes, timestamp: float, wire_len: int) -> Optional[PacketMeta]:
    """Decode Ethernet + IPv4 + L4 headers into metadata only."""
    if len(frame) < 34:
        return None
    ethertype = struct.unpack("!H", frame[12:14])[0]
    if ethertype != 0x0800:
        return None  # IPv4 only
    ip_start = 14
    ver_ihl = frame[ip_start]
    ihl = (ver_ihl & 0x0F) * 4
    if (ver_ihl >> 4) != 4 or len(frame) < ip_start + ihl:
        return None
    proto = frame[ip_start + 9]
    src_ip = socket.inet_ntoa(frame[ip_start + 12 : ip_start + 16])
    dst_ip = socket.inet_ntoa(frame[ip_start + 16 : ip_start + 20])
    l4_start = ip_start + ihl

    src_port = 0
    dst_port = 0
    tcp_flags = 0
    app_payload = b""

    if proto == 6 and len(frame) >= l4_start + 20:
        src_port, dst_port = struct.unpack("!HH", frame[l4_start : l4_start + 4])
        data_offset = ((frame[l4_start + 12] >> 4) & 0x0F) * 4
        tcp_flags = frame[l4_start + 13] & 0x3F
        app_payload = frame[l4_start + max(20, data_offset) :]
    elif proto == 17 and len(frame) >= l4_start + 8:
        src_port, dst_port = struct.unpack("!HH", frame[l4_start : l4_start + 4])
        app_payload = frame[l4_start + 8 :]
    elif proto != 1:
        return None

    dns_query = None
    dns_qtype = 0
    if proto == 17 and dst_port == 53 and len(app_payload) >= 12:
        qdcount = struct.unpack("!H", app_payload[4:6])[0]
        if qdcount >= 1:
            qname, next_pos = _parse_dns_name(app_payload, 12)
            if qname and next_pos + 2 <= len(app_payload):
                dns_query = qname
                dns_qtype = struct.unpack("!H", app_payload[next_pos : next_pos + 2])[0]

    is_tls = False
    cipher_cnt = 0
    ext_cnt = 0
    has_sni = False
    if proto == 6 and dst_port in (443, 8443) and app_payload:
        is_tls, cipher_cnt, ext_cnt, has_sni = _parse_tls_client_hello(app_payload)

    return PacketMeta(
        timestamp=timestamp,
        length=wire_len,
        src_ip=src_ip,
        dst_ip=dst_ip,
        src_port=src_port,
        dst_port=dst_port,
        proto=proto,
        tcp_flags=tcp_flags,
        dns_query=dns_query,
        dns_qtype=dns_qtype,
        is_tls_client_hello=is_tls,
        tls_cipher_count=cipher_cnt,
        tls_ext_count=ext_cnt,
        tls_has_sni=has_sni,
    )


def read_pcap(path: str) -> Iterator[PacketMeta]:
    """Stream PacketMeta records from a standard libpcap file in read-only mode."""
    with open(path, "rb") as fh:
        gh = fh.read(24)
        if len(gh) < 24:
            return
        magic = struct.unpack("<I", gh[:4])[0]
        endian = "<" if magic == PCAP_GLOBAL_MAGIC_LE else ">" if magic == PCAP_GLOBAL_MAGIC_BE else None
        if endian is None:
            raise ValueError(f"Unsupported PCAP magic header in {path}")
        while True:
            ph = fh.read(16)
            if len(ph) < 16:
                break
            ts_sec, ts_usec, incl_len, orig_len = struct.unpack(endian + "IIII", ph)
            frame = fh.read(incl_len)
            if len(frame) < incl_len:
                break
            ts = ts_sec + ts_usec / 1_000_000.0
            meta = decode_ethernet_frame(frame, ts, orig_len)
            if meta is not None:
                yield meta


def build_synthetic_frame(meta: PacketMeta) -> bytes:
    """Build a minimal raw Ethernet/IPv4/L4 frame for offline lab PCAP generation."""
    eth = b"\x00\x11\x22\x33\x44\x55\x66\x77\x88\x99\xaa\xbb\x08\x00"
    app = b""
    if meta.proto == 17 and meta.dst_port == 53 and meta.dns_query:
        qlabels = b"".join(bytes([len(p)]) + p.encode("ascii") for p in meta.dns_query.split(".") if p) + b"\x00"
        qtype = meta.dns_qtype or 1
        app = struct.pack("!HHHHHH", 0xBEEF, 0x0100, 1, 0, 0, 0) + qlabels + struct.pack("!HH", qtype, 1)
    elif meta.proto == 6 and meta.is_tls_client_hello:
        ciphers = b"\x13\x01\x13\x02" * max(1, meta.tls_cipher_count // 2)
        exts = (b"\x00\x00\x00\x00" if meta.tls_has_sni else b"") + b"\x00\x0d\x00\x00" * max(0, meta.tls_ext_count - 1)
        ch_body = (
            b"\x03\x03"
            + b"\xaa" * 32
            + b"\x00"
            + struct.pack("!H", len(ciphers))
            + ciphers
            + b"\x01\x00"
            + struct.pack("!H", len(exts))
            + exts
        )
        hs = b"\x01" + struct.pack("!I", len(ch_body))[1:] + ch_body
        app = b"\x16\x03\x01" + struct.pack("!H", len(hs)) + hs

    if meta.proto == 6:
        l4 = struct.pack("!HHIIHHHH", meta.src_port, meta.dst_port, 1000, 0, (5 << 12) | meta.tcp_flags, 65535, 0, 0) + app
    elif meta.proto == 17:
        l4 = struct.pack("!HHHH", meta.src_port, meta.dst_port, 8 + len(app), 0) + app
    else:
        l4 = b"\x08\x00\x00\x00\x00\x01\x00\x01" + app

    total_len = 20 + len(l4)
    ip = struct.pack(
        "!BBHHHBBH4s4s",
        0x45,
        0,
        total_len,
        1,
        0,
        64,
        meta.proto,
        0,
        socket.inet_aton(meta.src_ip),
        socket.inet_aton(meta.dst_ip),
    )
    return eth + ip + l4


def write_pcap(path: str, packets: list[PacketMeta]) -> None:
    """Write PacketMeta records into a standard libpcap file for deterministic scenario replay."""
    with open(path, "wb") as fh:
        fh.write(struct.pack("<IHHIIII", PCAP_GLOBAL_MAGIC_LE, 2, 4, 0, 0, 65535, PCAP_LINKTYPE_ETHERNET))
        for p in packets:
            raw = build_synthetic_frame(p)
            sec = int(p.timestamp)
            usec = int((p.timestamp - sec) * 1_000_000)
            fh.write(struct.pack("<IIII", sec, usec, len(raw), max(len(raw), p.length)))
            fh.write(raw)

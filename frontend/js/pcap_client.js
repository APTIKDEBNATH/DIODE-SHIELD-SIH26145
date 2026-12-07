/**
 * DIODE SHIELD // Simple Client-Side Binary .pcap Reader
 * Reads standard libpcap files offline inside the browser.
 */
window.DiodePcapClient = (() => {
  "use strict";

  const MAGIC_LE = 0xa1b2c3d4;

  function ipStr(view, off) {
    return `${view.getUint8(off)}.${view.getUint8(off + 1)}.${view.getUint8(off + 2)}.${view.getUint8(off + 3)}`;
  }

  function entropy(tokens) {
    if (!tokens.length) return 0;
    const map = new Map();
    for (const t of tokens) map.set(t, (map.get(t) || 0) + 1);
    let h = 0;
    for (const c of map.values()) {
      const p = c / tokens.length;
      h -= p * Math.log2(p);
    }
    return h;
  }

  function parseDnsName(bytes, start) {
    const out = [];
    let p = start;
    for (let step = 0; step < 32 && p < bytes.length; step++) {
      const len = bytes[p];
      if (!len) { p++; break; }
      if ((len & 0xc0) === 0xc0) { p += 2; break; }
      p++;
      const end = Math.min(bytes.length, p + len);
      let s = "";
      for (let i = p; i < end; i++) s += String.fromCharCode(bytes[i]);
      out.push(s);
      p = end;
    }
    return { name: out.join("."), next: p };
  }

  function parseBuffer(buf, fileName) {
    const view = new DataView(buf);
    if (view.byteLength < 24) throw new Error("Not a valid .pcap file.");
    const le = view.getUint32(0, true) === MAGIC_LE;

    let off = 24;
    const pkts = [];
    while (off + 16 <= view.byteLength) {
      const tsSec = view.getUint32(off, le);
      const tsUsec = view.getUint32(off + 4, le);
      const incl = view.getUint32(off + 8, le);
      const orig = view.getUint32(off + 12, le);
      off += 16;
      if (off + incl > view.byteLength) break;

      const frame = new Uint8Array(buf, off, incl);
      off += incl;
      if (frame.length < 34 || ((frame[12] << 8) | frame[13]) !== 0x0800) continue;

      const ipStart = 14;
      const ihl = (frame[ipStart] & 0x0f) * 4;
      const proto = frame[ipStart + 9];
      const fv = new DataView(frame.buffer, frame.byteOffset, frame.byteLength);
      const srcIp = ipStr(fv, ipStart + 12);
      const dstIp = ipStr(fv, ipStart + 16);
      const l4 = ipStart + ihl;

      let srcPort = 0, dstPort = 0, syn = false, dnsName = null, qtype = 0;
      if (proto === 6 && frame.length >= l4 + 20) {
        srcPort = fv.getUint16(l4, false);
        dstPort = fv.getUint16(l4 + 2, false);
        syn = Boolean(frame[l4 + 13] & 0x02);
      } else if (proto === 17 && frame.length >= l4 + 8) {
        srcPort = fv.getUint16(l4, false);
        dstPort = fv.getUint16(l4 + 2, false);
        if (dstPort === 53 && frame.length >= l4 + 20) {
          const dns = frame.subarray(l4 + 8);
          const res = parseDnsName(dns, 12);
          dnsName = res.name;
          if (res.next + 2 <= dns.length) qtype = (dns[res.next] << 8) | dns[res.next + 1];
        }
      }
      pkts.push({ ts: tsSec + tsUsec / 1e6, len: orig, srcIp, dstIp, srcPort, dstPort, proto, syn, dnsName, qtype });
    }

    if (!pkts.length) throw new Error("No IPv4 packets found in file.");

    const flows = new Map();
    const srcs = [], dstPorts = [], dnsChars = [], times = [];
    let bytes = 0, syns = 0, txt = 0;

    for (const p of pkts) {
      bytes += p.len;
      srcs.push(p.srcIp);
      dstPorts.push(String(p.dstPort));
      times.push(p.ts);
      if (p.syn) syns++;
      if (p.qtype === 16) txt++;
      if (p.dnsName) for (const ch of p.dnsName.split(".")[0]) dnsChars.push(ch);
      const key = `${p.srcIp}:${p.srcPort} -> ${p.dstIp}:${p.dstPort}`;
      flows.set(key, (flows.get(key) || 0) + 1);
    }

    const span = Math.max(0.01, pkts[pkts.length - 1].ts - pkts[0].ts);
    const mbps = (bytes * 8) / span / 1e6;
    const srcSpread = entropy(srcs);
    const dstPortSpread = entropy(dstPorts);
    const dnsRand = dnsChars.length ? entropy(dnsChars) : 2.1;
    const synRatio = syns / pkts.length;

    let timingScore = 0.12;
    if (flows.size === 1 && times.length >= 8) {
      const diffs = [];
      for (let i = 1; i < times.length; i++) if (times[i] - times[i - 1] > 1.0) diffs.push(times[i] - times[i - 1]);
      if (diffs.length >= 6) {
        const mean = diffs.reduce((a, b) => a + b, 0) / diffs.length;
        const std = Math.sqrt(diffs.reduce((a, b) => a + (b - mean) ** 2, 0) / diffs.length);
        timingScore = Math.max(0.05, Math.min(0.98, 1 - std / Math.max(1e-6, mean)));
      }
    }

    let scenarioId = 0;
    if (dstPortSpread >= 3.8 && synRatio >= 0.8) scenarioId = 5;
    else if (synRatio >= 0.85 && srcSpread < 1.2) scenarioId = 1;
    else if (timingScore >= 0.7 && span > 60 && mbps < 1.0) scenarioId = 2;
    else if (txt > 0 || dnsRand >= 4.2) scenarioId = 3;
    else if (dnsRand >= 3.6 && dnsChars.length > 0) scenarioId = 6;
    else if (span > 30 && mbps < 5.0 && synRatio >= 0.3) scenarioId = 4;
    else if (mbps >= 4.0 && synRatio < 0.1 && srcSpread < 0.5) scenarioId = 7;

    return {
      fileName,
      packetCount: pkts.length,
      flowCount: flows.size,
      mbps: Number(mbps.toFixed(1)),
      srcSpread: Number(srcSpread.toFixed(2)),
      timingScore: Number(timingScore.toFixed(2)),
      dnsRand: Number(dnsRand.toFixed(2)),
      scenarioId,
      topFlow: Array.from(flows.keys())[0]
    };
  }

  return { parseBuffer };
})();

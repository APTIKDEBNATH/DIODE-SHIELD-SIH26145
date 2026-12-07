/**
 * DIODE SHIELD // Simple-Language Minimal Console Logic
 */

(() => {
  "use strict";

  const SCENARIOS = [
    {
      id: 0,
      name: "Normal Traffic",
      explain: "Traffic looks normal. Connections come from many healthy users at steady speeds.",
      tag: "All Clear",
      hot: false,
      mbps: 620,
      flows: 12480,
      threats: 0,
      spread: 3.84,
      timing: 0.12,
      dns: 2.91,
      risk: "LOW",
      conf: 98.4,
      clue: "Healthy mix of traffic",
      reasons: [
        ["Normal Spread", 0.18, false],
        ["Random Timing", 0.12, false],
        ["Readable Domains", 0.15, false]
      ],
      advice: "No action needed. Everything on the one-way link is operating within normal ranges."
    },
    {
      id: 1,
      name: "SYN Flood (Connection Spam)",
      explain: "A huge burst of connection requests is flooding one target from a narrow set of addresses.",
      tag: "High Risk",
      hot: true,
      mbps: 1680,
      flows: 3820,
      threats: 42,
      spread: 0.28,
      timing: 0.18,
      dns: 2.94,
      risk: "HIGH",
      conf: 99.2,
      clue: "98% SYN requests & sender concentration",
      reasons: [
        ["Flood of SYN Requests", 0.92, true],
        ["Single-Source Overload", 0.78, true],
        ["Packet Speed Spike", 0.65, true]
      ],
      advice: "Ask the network team to turn on rate-limiting at the outer firewall before traffic enters the data diode. Because the link is one-way, never try to reply back through it."
    },
    {
      id: 2,
      name: "Hidden Beacon (C2 Check-In)",
      explain: "A computer inside is sending small, clockwork check-ins every 60 seconds to an outside server.",
      tag: "High Risk",
      hot: true,
      mbps: 644,
      flows: 12496,
      threats: 8,
      spread: 3.71,
      timing: 0.94,
      dns: 2.98,
      risk: "HIGH",
      conf: 97.6,
      clue: "Repeats every 60 seconds (94% match)",
      reasons: [
        ["Repeated 60s Timing", 0.94, true],
        ["Steady Packet Size", 0.56, true],
        ["Long Session Lifetime", 0.44, true]
      ],
      advice: "Check the internal computer's logs offline and disconnect it from the network for malware scanning."
    },
    {
      id: 3,
      name: "DNS Tunnel (Hidden Data)",
      explain: "Secret data is being disguised inside unusually long, scrambled web-lookup (DNS) requests.",
      tag: "High Risk",
      hot: true,
      mbps: 702,
      flows: 14110,
      threats: 16,
      spread: 3.42,
      timing: 0.31,
      dns: 4.42,
      risk: "HIGH",
      conf: 96.4,
      clue: "Scrambled TXT domain lookups (4.42 bits)",
      reasons: [
        ["Scrambled Domain Text", 0.89, true],
        ["High TXT Lookup Rate", 0.72, true],
        ["Unusual Name Length", 0.55, true]
      ],
      advice: "Block the suspicious domain on your internal DNS server using the separate admin network."
    },
    {
      id: 4,
      name: "Slow Drip Attack (Slowloris)",
      explain: "Very slow, long-lasting requests are quietly tying up server slots without triggering speed alarms.",
      tag: "Medium Risk",
      hot: true,
      mbps: 74,
      flows: 18640,
      threats: 11,
      spread: 3.11,
      timing: 0.43,
      dns: 2.90,
      risk: "MEDIUM",
      conf: 84.5,
      clue: "Long-lived low-speed connections",
      reasons: [
        ["Very Long Wait Time", 0.81, true],
        ["Incomplete Requests", 0.62, true],
        ["Low Bandwidth", 0.2, false]
      ],
      advice: "Tighten request timeout settings on your web server or reverse proxy via the separate management panel."
    },
    {
      id: 5,
      name: "Port Scan",
      explain: "One sender is knocking on hundreds of different network ports to see which services are open.",
      tag: "Medium Risk",
      hot: true,
      mbps: 188,
      flows: 16920,
      threats: 19,
      spread: 2.18,
      timing: 0.27,
      dns: 2.90,
      risk: "MEDIUM",
      conf: 88.2,
      clue: "Many different target ports probed",
      reasons: [
        ["Many Ports Tested", 0.88, true],
        ["Single Scanner Address", 0.64, true],
        ["Short Probe Bursts", 0.48, true]
      ],
      advice: "Verify whether this matches a scheduled security scan; if unauthorized, block the source IP at the perimeter."
    },
    {
      id: 6,
      name: "Random Domains (DGA)",
      explain: "Software is generating gibberish website names to try reaching an attacker's command server.",
      tag: "High Risk",
      hot: true,
      mbps: 236,
      flows: 17820,
      threats: 23,
      spread: 3.02,
      timing: 0.38,
      dns: 4.08,
      risk: "HIGH",
      conf: 91.5,
      clue: "High-randomness domain lookups",
      reasons: [
        ["Gibberish Domain Names", 0.85, true],
        ["Failed Lookup Spikes", 0.71, true],
        ["Rapid Query Bursts", 0.42, true]
      ],
      advice: "Check which internal device is making these lookups and quarantine it using your offline management tools."
    },
    {
      id: 7,
      name: "Data Spike (Large Transfer)",
      explain: "An unusually large, continuous stream of data is staging toward a single destination.",
      tag: "High Risk",
      hot: true,
      mbps: 1320,
      flows: 6140,
      threats: 31,
      spread: 1.34,
      timing: 0.22,
      dns: 3.62,
      risk: "HIGH",
      conf: 95.1,
      clue: "Sudden heavy transfer from few hosts",
      reasons: [
        ["Sustained Speed Jump", 0.88, true],
        ["Concentrated Flow", 0.74, true],
        ["Large Packet Sizes", 0.52, true]
      ],
      advice: "Confirm with the data owner whether a scheduled backup is running; otherwise escalate to Incident Response."
    }
  ];

  const $ = (id) => document.getElementById(id);
  const canvas = $("trafficCanvas");
  const ctx = canvas.getContext("2d");

  let active = 0;
  let speed = 1;
  let paused = false;
  let pcapMode = false;
  let alerts = [];
  let tick = 0;
  let phase = 0;
  let timer = null;

  const fmt = (n) => Math.round(n).toLocaleString("en-US");

  function setCheck(boxId, valId, barId, descId, ratio, valText, descText, isHot) {
    $(valId).textContent = valText;
    $(barId).style.width = `${Math.max(4, Math.min(100, ratio * 100))}%`;
    $(descId).textContent = descText;
    $(boxId).classList.toggle("alert", isHot);
  }

  function updateChecks(spread, timing, dns) {
    setCheck(
      "chkSpread", "valSpread", "barSpread", "descSpread",
      spread / 4.5, `${spread.toFixed(2)} / 4.5`,
      spread < 1.5 ? "Warning: Traffic concentrated from very few senders" : "Healthy mix of different senders",
      spread < 1.5
    );
    setCheck(
      "chkTiming", "valTiming", "barTiming", "descTiming",
      timing, `${Math.round(timing * 100)}%`,
      timing > 0.7 ? "Warning: Steady repeating check-in pattern" : "Normal random arrival times",
      timing > 0.7
    );
    setCheck(
      "chkDns", "valDns", "barDns", "descDns",
      dns / 5.0, `${dns.toFixed(2)} / 5.0`,
      dns > 3.8 ? "Warning: Random or hidden text in domain names" : "Standard readable domain names",
      dns > 3.8
    );
  }

  function setScenario(idx, fromPcap = false) {
    active = idx;
    pcapMode = fromPcap;
    const s = SCENARIOS[idx];

    document.querySelectorAll(".scn-btn").forEach((b) => {
      b.classList.toggle("active", +b.dataset.scn === idx);
    });

    if (!fromPcap) {
      $("sourceLabel").textContent = "Upload your own file to check the diagnostics";
    }

    $("scnExplain").textContent = s.explain;
    $("scnStatusTag").textContent = s.tag;
    $("scnStatusTag").className = s.hot ? "status-tag hot" : "status-tag";

    $("valSpeed").textContent = fmt(s.mbps);
    $("valFlows").textContent = fmt(s.flows);
    $("valThreats").textContent = fmt(s.threats);
    document.querySelectorAll(".metric-num").forEach((el) => {
      el.classList.remove("metric-pop");
      void el.offsetWidth;
      el.classList.add("metric-pop");
    });
    updateChecks(s.spread, s.timing, s.dns);

    if (!fromPcap) {
      pushAlert(idx);
      renderAlerts();
    }
  }

  function pushAlert(idx, custom) {
    if (idx === 0 && !custom && alerts.length > 0) return;
    const s = SCENARIOS[idx];
    const srcs = ["10.24.18.7", "172.18.4.22", "10.8.0.143", "198.51.100.19"];
    const dsts = ["10.24.0.12:443", "10.24.0.53:53", "172.18.1.9:8443"];
    alerts.unshift({
      id: "ALT-" + String(Date.now()).slice(-6) + "-" + Math.floor(Math.random() * 90 + 10),
      time: new Date().toISOString().slice(11, 19),
      name: custom?.name || s.name,
      risk: s.risk,
      route: custom?.route || `${srcs[idx % srcs.length]} -> ${dsts[idx % dsts.length]}`,
      conf: Number(Math.min(99.8, Math.max(65, s.conf + (Math.random() * 2 - 1))).toFixed(1)),
      clue: custom?.clue || s.clue,
      reasons: s.reasons,
      advice: s.advice
    });
    if (alerts.length > 50) alerts.pop();
  }

  function renderAlerts() {
    const q = $("searchBox").value.toLowerCase().trim();
    const rf = $("riskFilter").value;
    const rows = alerts.filter((a) => {
      const rOk = rf === "ALL" || a.risk === rf;
      const qOk = !q || [a.name, a.route, a.clue, a.risk].join(" ").toLowerCase().includes(q);
      return rOk && qOk;
    });

    $("alertBody").innerHTML = rows
      .map(
        (a) =>
          `<tr data-id="${a.id}">
            <td style="font-family:var(--font-mono);font-size:12px">${a.time}</td>
            <td><strong>${a.name}</strong></td>
            <td><span class="risk-pill ${a.risk === "HIGH" ? "high" : ""}">${a.risk}</span></td>
            <td style="font-family:var(--font-mono);font-size:12px">${a.route}</td>
            <td>${a.conf}%</td>
            <td style="color:var(--text-secondary)">${a.clue}</td>
          </tr>`
      )
      .join("");
    $("emptyMsg").hidden = rows.length > 0;
  }

  function openDrawer(a) {
    $("dRisk").textContent = `${a.risk} RISK · ${a.conf}% CONFIDENCE`;
    $("dTitle").textContent = a.name;

    const pairs = [
      ["Time (UTC)", a.time],
      ["Connection", a.route],
      ["Main Clue", a.clue],
      ["Data Sent Back", "0 Bytes (One-Way Safe)"]
    ];
    $("dPairs").innerHTML = pairs.map(([k, v]) => `<div class="info-box"><span>${k}</span><b>${v}</b></div>`).join("");

    $("dReasons").innerHTML = a.reasons
      .map(
        ([lbl, w, hot]) =>
          `<div class="reason-row">
            <span>${lbl}</span>
            <div class="reason-bar"><i class="${hot ? "hot" : ""}" style="width:${Math.round(w * 100)}%"></i></div>
            <strong style="text-align:right">${Math.round(w * 100)}%</strong>
          </div>`
      )
      .join("");

    $("dAdvice").textContent = a.advice;
    $("drawer").classList.add("open");
    $("backdrop").classList.add("open");
    $("drawer").setAttribute("aria-hidden", "false");
  }

  function closeDrawer() {
    $("drawer").classList.remove("open");
    $("backdrop").classList.remove("open");
    $("drawer").setAttribute("aria-hidden", "true");
  }

  function resizeCanvas() {
    const dpr = window.devicePixelRatio || 1;
    const rect = canvas.getBoundingClientRect();
    canvas.width = Math.max(1, Math.floor(rect.width * dpr));
    canvas.height = Math.max(1, Math.floor(rect.height * dpr));
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  function drawChart() {
    const rect = canvas.getBoundingClientRect();
    const w = rect.width, h = rect.height;
    if (!w || !h) return;

    const isDark = document.body.classList.contains("dark-theme");
    const pineCol = isDark ? "#2dd4bf" : "#14534a";
    const copperCol = isDark ? "#e88d6d" : "#9e3d1c";
    const gridCol = isDark ? "rgba(255,255,255,0.06)" : "rgba(16,24,22,0.06)";

    ctx.clearRect(0, 0, w, h);
    ctx.strokeStyle = gridCol;
    ctx.lineWidth = 1;
    for (let y = 30; y < h; y += 44) {
      ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke();
    }

    const s = SCENARIOS[active];
    const n = Math.max(48, Math.floor(w / 8));
    const base = h * 0.86;
    const amp = h * 0.65;
    const intensity = Math.min(1, s.mbps / 1800);

    for (let i = 0; i < n; i++) {
      const wave = Math.sin(i * 0.25 + phase) * 0.1 + Math.cos(i * 0.09 - phase * 0.5) * 0.06;
      let spike = 0;
      if (active === 1) spike = Math.sin(i * 0.4 + phase * 1.6) > 0.4 ? 0.34 : 0.1;
      if (active === 2) spike = i % 9 === 0 ? 0.3 : 0;
      if (active === 3 || active === 6) spike = Math.sin(i * 0.7 + phase) > 0.7 ? 0.26 : 0;
      if (active === 5) spike = i % 11 === 0 ? 0.28 : 0;
      if (active === 7) spike = 0.22 + Math.sin(i * 0.15 + phase) * 0.08;

      const v = Math.max(0.05, Math.min(0.95, 0.12 + intensity * 0.38 + wave + spike));
      const x = (i * w) / n + 1;
      const bw = Math.max(2, w / n - 3);
      const y = base - v * amp;

      ctx.fillStyle = v > 0.62 && active !== 0 ? copperCol : pineCol;
      ctx.fillRect(x, y, bw, base - y);
    }

    if (!paused) phase += 0.015 * speed;
  }

  function animate() {
    drawChart();
    requestAnimationFrame(animate);
  }

  function resetLoop() {
    if (timer) clearInterval(timer);
    timer = setInterval(() => {
      if (paused || pcapMode) return;
      tick++;
      const s = SCENARIOS[active];
      const jitter = 1 + Math.sin(tick * 0.7) * 0.015;
      $("valSpeed").textContent = fmt(s.mbps * jitter);
      $("valFlows").textContent = fmt(s.flows * (1 + (Math.random() - 0.5) * 0.012));
      if (active !== 0 && tick % 8 === 0) {
        pushAlert(active);
        renderAlerts();
      }
    }, Math.max(120, Math.round(550 / speed)));
  }

  // Events
  document.querySelectorAll(".scn-btn").forEach((b) => {
    b.addEventListener("click", () => setScenario(+b.dataset.scn, false));
  });

  $("speedSlider").addEventListener("input", (e) => {
    speed = parseFloat(e.target.value) || 1;
    $("speedReadout").textContent = speed.toFixed(1) + "X";
    resetLoop();
  });

  $("pauseBtn").addEventListener("click", () => {
    paused = !paused;
    $("pauseBtn").textContent = paused ? "Resume" : "Pause";
    $("pauseBtn").classList.toggle("is-paused", paused);
    $("pauseBtn").setAttribute("aria-pressed", String(paused));
  });

  $("pcapFile").addEventListener("change", async (e) => {
    const file = e.target.files?.[0];
    if (!file || !window.DiodePcapClient) return;
    try {
      const buf = await file.arrayBuffer();
      const res = window.DiodePcapClient.parseBuffer(buf, file.name);
      setScenario(res.scenarioId, true);
      $("sourceLabel").textContent = `Diagnostics for ${res.fileName} (${res.packetCount} packets)`;
      $("valSpeed").textContent = res.mbps;
      $("valFlows").textContent = fmt(res.flowCount);
      $("valThreats").textContent = res.scenarioId === 0 ? "0" : "1";
      updateChecks(res.srcSpread, res.timingScore, res.dnsRand);
      pushAlert(res.scenarioId, {
        route: res.topFlow,
        clue: `Loaded from ${res.fileName} (${res.packetCount} packets)`
      });
      renderAlerts();
    } catch (err) {
      $("sourceLabel").textContent = `Could not read file: ${err.message}`;
    } finally {
      e.target.value = "";
    }
  });

  $("resetLiveBtn").addEventListener("click", () => setScenario(active, false));
  $("searchBox").addEventListener("input", renderAlerts);
  $("riskFilter").addEventListener("change", renderAlerts);
  $("clearBtn").addEventListener("click", () => { alerts = []; renderAlerts(); });
  $("exportBtn").addEventListener("click", () => {
    const blob = new Blob([JSON.stringify({ tx_bytes: 0, alerts }, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `diode_shield_alerts_${Date.now()}.json`;
    a.click();
    URL.revokeObjectURL(url);
  });

  $("alertBody").addEventListener("click", (e) => {
    const tr = e.target.closest("tr[data-id]");
    if (tr) {
      const item = alerts.find((x) => x.id === tr.dataset.id);
      if (item) openDrawer(item);
    }
  });

  $("closeDrawer").addEventListener("click", closeDrawer);
  $("backdrop").addEventListener("click", closeDrawer);
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeDrawer(); });
  window.addEventListener("resize", resizeCanvas);

  // Init (supports ?scenario=X from landing page)
  const p = new URLSearchParams(window.location.search).get("scenario");
  const initIdx = Number(p);
  setScenario(Number.isInteger(initIdx) && initIdx >= 0 && initIdx < SCENARIOS.length ? initIdx : 0);
  resizeCanvas();
  requestAnimationFrame(animate);
  resetLoop();
})();

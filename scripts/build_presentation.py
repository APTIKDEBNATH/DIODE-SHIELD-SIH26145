"""
build_presentation.py
Generates a clean, minimal 8-slide widescreen (16:9) PowerPoint presentation for
DIODE SHIELD // NTRO SIH26145 keeping the exact 8-slide structure and
Mineral Alabaster, Deep Pine, and Copper palette with minimal, punchy copy.
"""

import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

OUT_PATH = os.path.join(os.getcwd(), "SIH26145_DIODE_SHIELD_Presentation.pptx")

BG_MAIN = RGBColor(0xF2, 0xF4, 0xF3)
CARD_BG = RGBColor(0xFF, 0xFF, 0xFF)
PINE = RGBColor(0x14, 0x53, 0x4A)
PINE_LIGHT = RGBColor(0xE4, 0xF0, 0xED)
COPPER = RGBColor(0x9E, 0x3D, 0x1C)
COPPER_BG = RGBColor(0xF6, 0xEB, 0xE6)
INK = RGBColor(0x10, 0x18, 0x16)
MUTED = RGBColor(0x4E, 0x5D, 0x58)
LINE = RGBColor(0xD2, 0xDA, 0xD7)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

FONT_SERIF = "Georgia"
FONT_SANS = "Segoe UI"
FONT_MONO = "Consolas"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK_LAYOUT = prs.slide_layouts[6]


def new_slide(bg_color=BG_MAIN):
    slide = prs.slides.add_slide(BLANK_LAYOUT)
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = bg_color
    return slide


def add_rect(slide, x, y, w, h, fill=CARD_BG, border=LINE, border_pt=1.0, rounded=False):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    if rounded:
        try:
            shp.adjustments[0] = 0.06
        except Exception:
            pass
    if fill is not None:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
    else:
        shp.fill.background()
    if border is not None:
        shp.line.color.rgb = border
        shp.line.width = Pt(border_pt)
    else:
        shp.line.fill.background()
    return shp


def add_text(
    slide,
    x,
    y,
    w,
    h,
    text,
    size=12,
    color=INK,
    bold=False,
    italic=False,
    font=FONT_SANS,
    align=PP_ALIGN.LEFT,
    valign=MSO_ANCHOR.TOP,
):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(0.02)
    tf.margin_right = Inches(0.02)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.name = font
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.italic = italic
    r.font.color.rgb = color
    return tb


def add_header(slide, page_num, kicker, title, subtitle):
    add_text(
        slide, 0.55, 0.24, 9.0, 0.25,
        "DIODE SHIELD  •  UNIDIRECTIONAL THREAT DETECTION (SIH26145)",
        size=9, color=MUTED, bold=True, font=FONT_MONO,
    )
    add_text(
        slide, 11.3, 0.24, 1.48, 0.25,
        f"{page_num:02d} / 08",
        size=9, color=MUTED, bold=True, font=FONT_MONO, align=PP_ALIGN.RIGHT,
    )
    add_rect(slide, 0.55, 0.52, 12.23, 0.015, fill=LINE, border=None)
    add_text(slide, 0.55, 0.62, 12.2, 0.25, kicker, size=10, color=COPPER, bold=True, font=FONT_MONO)
    add_text(slide, 0.55, 0.85, 12.2, 0.48, title, size=24, color=INK, bold=True, font=FONT_SERIF)
    add_text(slide, 0.55, 1.33, 12.2, 0.34, subtitle, size=12.5, color=MUTED, font=FONT_SANS)


# ==============================================================================
# SLIDE 1: HERO + LIVE PIPELINE PREVIEW
# ==============================================================================
s1 = new_slide()
add_text(s1, 0.65, 0.72, 6.2, 0.28, "NTRO SIH26145  •  ONE-WAY OPTICAL SECURITY", size=10, color=COPPER, bold=True, font=FONT_MONO)
add_text(s1, 0.65, 1.08, 6.4, 0.88, "DIODE SHIELD", size=44, color=INK, bold=True, font=FONT_SERIF)
add_text(
    s1, 0.65, 2.02, 6.1, 0.65,
    "One Fibre In. Every Threat Exposed.\nAI threat detection with zero return bytes.",
    size=16, color=MUTED,
)

for idx, (num, lbl) in enumerate([("42", "Forward Signals"), ("8", "Threat Classes"), ("0 B", "Data Sent Back")]):
    cx = 0.65 + idx * 2.1
    add_rect(s1, cx, 3.12, 1.95, 1.25, fill=CARD_BG, border=LINE, rounded=True)
    add_rect(s1, cx, 3.12, 1.95, 0.06, fill=PINE, border=None)
    add_text(s1, cx + 0.14, 3.28, 1.67, 0.5, num, size=28, color=PINE, bold=True, font=FONT_SERIF)
    add_text(s1, cx + 0.14, 3.85, 1.67, 0.35, lbl, size=11.5, color=MUTED, bold=True)

add_rect(s1, 0.65, 4.72, 6.15, 0.5, fill=PINE_LIGHT, border=LINE, rounded=True)
add_text(
    s1, 0.8, 4.82, 5.85, 0.3,
    "One-Way Flows   •   Hybrid AI   •   Plain Explanations",
    size=11, color=PINE, bold=True, font=FONT_MONO, align=PP_ALIGN.CENTER,
)
add_text(s1, 0.65, 6.45, 6.2, 0.35, "01 / 08   •   Air-Gap Ready", size=10, color=MUTED, font=FONT_MONO)

# Right Zone: LIVE PIPELINE PREVIEW
add_rect(s1, 7.25, 0.72, 5.45, 6.08, fill=CARD_BG, border=LINE, rounded=True)
add_rect(s1, 7.25, 0.72, 5.45, 0.48, fill=PINE, border=None)
add_text(s1, 7.45, 0.82, 5.05, 0.28, "LIVE PIPELINE PREVIEW", size=10.5, color=WHITE, bold=True, font=FONT_MONO)

add_rect(s1, 7.55, 1.48, 4.85, 1.25, fill=BG_MAIN, border=LINE, rounded=True)
add_text(s1, 7.72, 1.6, 4.5, 0.25, "INCOMING PACKET METADATA", size=9.5, color=COPPER, bold=True, font=FONT_MONO)
add_text(s1, 7.72, 1.9, 4.5, 0.36, "10.8.0.143 -> 203.0.113.88:8443", size=12.5, color=INK, bold=True, font=FONT_MONO)
add_text(s1, 7.72, 2.32, 4.5, 0.3, "60s Repeat Timing  |  TX: 0 Bytes", size=10, color=MUTED, font=FONT_MONO)

add_text(s1, 9.7, 2.86, 0.6, 0.4, "↓", size=22, color=PINE, bold=True, align=PP_ALIGN.CENTER)

add_rect(s1, 7.55, 3.36, 4.85, 3.12, fill=PINE_LIGHT, border=PINE, border_pt=1.2, rounded=True)
add_text(s1, 7.72, 3.52, 4.5, 0.25, "AI DETECTION OUTPUT", size=9.5, color=PINE, bold=True, font=FONT_MONO)
add_text(s1, 7.72, 3.84, 4.5, 0.4, "Hidden C2 Beacon (T1071.001)", size=16, color=INK, bold=True, font=FONT_SERIF)
add_text(s1, 7.72, 4.35, 4.5, 0.72, "Flagged at 97.6% confidence using packet timing only — no payload opened.", size=12, color=INK)
add_rect(s1, 7.72, 5.25, 4.5, 0.46, fill=CARD_BG, border=LINE, rounded=True)
add_text(s1, 7.85, 5.35, 4.25, 0.26, "Main Clue: Repeated 60s Timing (94%)", size=10.5, color=COPPER, bold=True, font=FONT_MONO)
add_rect(s1, 7.72, 5.84, 4.5, 0.46, fill=COPPER_BG, border=COPPER, rounded=True)
add_text(s1, 7.85, 5.94, 4.25, 0.26, "Action: Isolate host offline (0 B sent back)", size=10.5, color=COPPER, bold=True, font=FONT_MONO)


# ==============================================================================
# SLIDE 2: WHY WE BUILT IT
# ==============================================================================
s2 = new_slide()
add_header(
    s2, 2, "WHY WE BUILT IT",
    "Normal IDS fails on one-way links — DIODE SHIELD doesn't",
    "Data diodes block return traffic, blinding tools that expect two-way replies.",
)

add_rect(s2, 0.55, 1.88, 5.95, 4.15, fill=CARD_BG, border=LINE, rounded=True)
add_rect(s2, 0.55, 1.88, 5.95, 0.07, fill=COPPER, border=None)
add_text(s2, 0.78, 2.06, 5.5, 0.25, "THE PROBLEM", size=10, color=COPPER, bold=True, font=FONT_MONO)

for i, (pt, pd) in enumerate([
    ("Needs Two-Way Handshakes", "Traditional IDS waits for replies that never arrive across a diode."),
    ("Encrypted Payloads", "Over 90% of traffic is encrypted, making content inspection useless."),
    ("False Alarms & Leakage", "Public datasets leak TTL shortcuts and flood analysts with false alerts."),
]):
    py = 2.46 + i * 1.14
    add_rect(s2, 0.78, py, 5.48, 0.96, fill=BG_MAIN, border=LINE, rounded=True)
    add_text(s2, 0.94, py + 0.12, 5.15, 0.28, pt, size=13.5, color=INK, bold=True)
    add_text(s2, 0.94, py + 0.44, 5.15, 0.42, pd, size=11, color=MUTED)

add_rect(s2, 6.83, 1.88, 5.95, 4.15, fill=CARD_BG, border=LINE, rounded=True)
add_rect(s2, 6.83, 1.88, 5.95, 0.07, fill=PINE, border=None)
add_text(s2, 7.06, 2.06, 5.5, 0.25, "OUR SOLUTION", size=10, color=PINE, bold=True, font=FONT_MONO)

for i, (st, sd) in enumerate([
    ("42 Forward-Only Signals", "Reads packet headers, sizes, and arrival timing with zero return state."),
    ("4-Tier Hybrid AI", "Combines fast rules, calibrated GBDT, Isolation Forest, and beacon timing."),
    ("Clear Ranked Alerts", "Sorts top risks first and shows plain reasons for every flag."),
]):
    sy = 2.46 + i * 1.14
    add_rect(s2, 7.06, sy, 5.48, 0.96, fill=PINE_LIGHT, border=LINE, rounded=True)
    add_text(s2, 7.22, sy + 0.12, 5.15, 0.28, st, size=13.5, color=INK, bold=True)
    add_text(s2, 7.22, sy + 0.44, 5.15, 0.42, sd, size=11, color=MUTED)

add_rect(s2, 0.55, 6.28, 12.23, 0.72, fill=COPPER_BG, border=COPPER, rounded=True)
add_text(s2, 0.78, 6.38, 11.8, 0.22, "SAFETY LOCK", size=9.5, color=COPPER, bold=True, font=FONT_MONO)
add_text(s2, 0.78, 6.62, 11.8, 0.28, "Zero bytes ever leave the monitor — all fixes run on the separate admin network.", size=12, color=INK, bold=True)


# ==============================================================================
# SLIDE 3: SYSTEM ARCHITECTURE (4-LAYER STACK)
# ==============================================================================
s3 = new_slide()
add_header(
    s3, 3, "SYSTEM ARCHITECTURE",
    "4-layer architecture from optical tap to live console",
    "Clean separation between web UI, zero-TX capture, AI scoring, and offline storage.",
)

layers = [
    ("LAYER 1  •  WEB INTERFACE", "Editorial Overview (index.html)", "Clean light/dark landing page.", "Live Console (console.html)", "8 scenarios, .pcap upload & alert drawer.", PINE),
    ("LAYER 2  •  SAFE INGEST", "PCAP Reader (pcap_reader.py)", "Reads Ethernet, IPv4, TCP/UDP & DNS headers.", "Zero-TX Guard (diode_guard.py)", "Blocks any outbound send (0 Bytes).", COPPER),
    ("LAYER 3  •  AI ENGINE", "One-Way Flows (flow_table.py)", "Groups 5-tuple streams & 42 forward signals.", "Hybrid Scorer (inference_engine.py)", "Fast rules, GBDT, IsoForest & timing.", PINE),
    ("LAYER 4  •  MODELS & XAI", "Trained Bundle (data/)", "Calibrated model & 8 .pcap test traces.", "Explanations (attribution_explainer.py)", "Feature clues + MITRE ATT&CK steps.", INK),
]

for i, (ltitle, c1t, c1d, c2t, c2d, col) in enumerate(layers):
    ly = 1.84 + i * 1.32
    add_rect(s3, 0.55, ly, 12.23, 1.06, fill=CARD_BG, border=LINE, rounded=True)
    add_rect(s3, 0.55, ly, 0.1, 1.06, fill=col, border=None)
    add_text(s3, 0.8, ly + 0.08, 11.5, 0.22, ltitle, size=9.5, color=col, bold=True, font=FONT_MONO)

    add_rect(s3, 0.8, ly + 0.34, 5.75, 0.6, fill=BG_MAIN, border=LINE, rounded=True)
    add_text(s3, 0.92, ly + 0.37, 5.5, 0.24, c1t, size=11.5, color=INK, bold=True)
    add_text(s3, 0.92, ly + 0.62, 5.5, 0.26, c1d, size=10, color=MUTED)

    add_rect(s3, 6.78, ly + 0.34, 5.75, 0.6, fill=BG_MAIN, border=LINE, rounded=True)
    add_text(s3, 6.9, ly + 0.37, 5.5, 0.24, c2t, size=11.5, color=INK, bold=True)
    add_text(s3, 6.9, ly + 0.62, 5.5, 0.26, c2d, size=10, color=MUTED)

    if i < 3:
        add_text(s3, 6.4, ly + 1.04, 0.5, 0.28, "↓", size=14, color=PINE, bold=True, align=PP_ALIGN.CENTER)


# ==============================================================================
# SLIDE 4: HYBRID DETECTION PIPELINE
# ==============================================================================
s4 = new_slide()
add_header(
    s4, 4, "DETECTION PIPELINE",
    "How every one-way flow is scored",
    "Three clean steps turn raw packet headers into ranked, explainable alerts.",
)

stages = [
    ("F", "FEATURES", "42 Forward Signals", "Measures packet timing, size spread, TCP flags, IP entropy, and DNS randomness.", "Zero TTL or reply fields used.", PINE),
    ("M", "MODEL TIERS", "4 AI Detectors", "Runs fast flood rules, calibrated GBDT, Isolation Forest outliers, and beacon timing.", "Catches both known & new attacks.", COPPER),
    ("X", "EXPLAIN", "Clues & Next Steps", "Ranks top threats first, shows top driver bars, and gives safe offline fixes.", "MITRE ATT&CK mapped.", PINE),
]

for i, (badge, tag, title, desc, rule, col) in enumerate(stages):
    sx = 0.55 + i * 4.22
    add_rect(s4, sx, 1.9, 3.78, 4.1, fill=CARD_BG, border=LINE, rounded=True)
    add_rect(s4, sx + 0.22, 2.15, 0.48, 0.48, fill=col, border=None, rounded=True)
    add_text(s4, sx + 0.22, 2.19, 0.48, 0.4, badge, size=18, color=WHITE, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    add_text(s4, sx + 0.82, 2.15, 2.75, 0.24, tag, size=9.5, color=col, bold=True, font=FONT_MONO)
    add_text(s4, sx + 0.82, 2.4, 2.75, 0.3, title, size=14.5, color=INK, bold=True)
    add_text(s4, sx + 0.22, 2.95, 3.34, 1.55, desc, size=12.5, color=MUTED)
    add_rect(s4, sx + 0.22, 4.95, 3.34, 0.78, fill=BG_MAIN, border=LINE, rounded=True)
    add_text(s4, sx + 0.34, 5.12, 3.1, 0.45, rule, size=11, color=INK, bold=True, valign=MSO_ANCHOR.MIDDLE)
    if i < 2:
        add_text(s4, sx + 3.82, 3.65, 0.38, 0.45, "→", size=22, color=PINE, bold=True, align=PP_ALIGN.CENTER)

add_rect(s4, 0.55, 6.26, 12.23, 0.74, fill=PINE_LIGHT, border=PINE, rounded=True)
add_text(s4, 0.78, 6.36, 11.8, 0.22, "WHY HYBRID?", size=9.5, color=PINE, bold=True, font=FONT_MONO)
add_text(s4, 0.78, 6.6, 11.8, 0.28, "No single model catches fast floods, 60s beacons, and zero-day spikes together — our 4-tier core does.", size=12, color=INK, bold=True)


# ==============================================================================
# SLIDE 5: MODEL TRAINING — STEP 1
# ==============================================================================
s5 = new_slide()
add_header(
    s5, 5, "MODEL TRAINING — STEP 1",
    "A clean, leakage-free training dataset",
    "Built from scratch to avoid the TTL shortcuts found in legacy datasets.",
)

for i, (num, title, desc) in enumerate([
    ("3,600", "Normal Flows", "Healthy TCP, UDP, TLS & DNS traffic."),
    ("× 450", "Per Attack Type", "7 distinct one-way attack classes."),
    ("6,750", "Total Flows", "Balanced CSV + 8 binary .pcap traces."),
]):
    dx = 0.55 + i * 4.18
    add_rect(s5, dx, 1.95, 3.88, 2.3, fill=CARD_BG, border=LINE, rounded=True)
    add_rect(s5, dx, 1.95, 3.88, 0.07, fill=PINE if i != 1 else COPPER, border=None)
    add_text(s5, dx + 0.24, 2.2, 3.4, 0.65, num, size=36, color=PINE if i != 1 else COPPER, bold=True, font=FONT_SERIF)
    add_text(s5, dx + 0.24, 2.94, 3.4, 0.35, title, size=15, color=INK, bold=True)
    add_text(s5, dx + 0.24, 3.35, 3.4, 0.65, desc, size=12, color=MUTED)

add_rect(s5, 0.55, 4.65, 12.23, 2.25, fill=CARD_BG, border=LINE, rounded=True)
add_text(s5, 0.8, 4.84, 11.7, 0.26, "75 / 25 STRATIFIED SPLIT (SEED = 42)", size=10.5, color=COPPER, bold=True, font=FONT_MONO)
add_text(s5, 0.8, 5.14, 11.7, 0.3, "Every attack class is evenly split — test flows are never seen during training.", size=12, color=MUTED)

add_rect(s5, 0.8, 5.6, 8.75, 0.62, fill=PINE, border=None, rounded=True)
add_text(s5, 0.95, 5.74, 8.4, 0.32, "TRAINING SET — 75%  (5,062 flows)", size=12, color=WHITE, bold=True, font=FONT_MONO)
add_rect(s5, 9.65, 5.6, 2.85, 0.62, fill=COPPER, border=None, rounded=True)
add_text(s5, 9.72, 5.74, 2.7, 0.32, "TEST — 25% (1,688)", size=11.5, color=WHITE, bold=True, font=FONT_MONO, align=PP_ALIGN.CENTER)
add_text(s5, 0.8, 6.42, 11.7, 0.28, "Includes scenario_0..7.pcap + all_scenarios_combined.pcap", size=10.5, color=MUTED, font=FONT_MONO)


# ==============================================================================
# SLIDE 6: MODEL TRAINING — STEP 2
# ==============================================================================
s6 = new_slide()
add_header(
    s6, 6, "MODEL TRAINING — STEP 2",
    "How the models learn without payloads",
    "Lightweight CPU models trained locally with zero cloud calls.",
)

for i, (num, title, desc) in enumerate([
    ("01", "Calibrated GBDT", "200-tree classifier with Platt scaling so risk % scores stay accurate."),
    ("02", "Isolation Forest", "Trained only on normal traffic to spot unseen zero-day spikes."),
    ("03", "Timing & Fast Rules", "Tracks 64-event repeat patterns for 60s beacons & instant floods."),
]):
    mx = 0.55 + i * 4.18
    add_rect(s6, mx, 1.92, 3.88, 2.68, fill=CARD_BG, border=LINE, rounded=True)
    add_text(s6, mx + 0.22, 2.12, 1.0, 0.45, num, size=24, color=COPPER, bold=True, font=FONT_MONO)
    add_text(s6, mx + 0.22, 2.66, 3.44, 0.35, title, size=15.5, color=INK, bold=True)
    add_text(s6, mx + 0.22, 3.12, 3.44, 1.2, desc, size=12, color=MUTED)

add_rect(s6, 0.55, 4.92, 5.95, 2.0, fill=CARD_BG, border=LINE, rounded=True)
add_text(s6, 0.78, 5.12, 5.5, 0.25, "8 SCENARIOS CLASSIFIED", size=10, color=PINE, bold=True, font=FONT_MONO)
add_text(
    s6, 0.78, 5.48, 5.5, 1.2,
    "Normal  •  SYN Flood  •  Hidden Beacon  •  DNS Tunnel\nSlow Drip  •  Port Scan  •  Random Domains  •  Data Spike",
    size=12.5, color=INK, bold=True,
)

add_rect(s6, 6.83, 4.92, 5.95, 2.0, fill=CARD_BG, border=LINE, rounded=True)
add_text(s6, 7.06, 5.12, 5.5, 0.25, "TOP SIGNAL CLUES", size=10, color=COPPER, bold=True, font=FONT_MONO)
add_text(
    s6, 7.06, 5.48, 5.5, 1.2,
    "syn_ratio  •  src_ip_entropy  •  periodicity_autocorr\ndns_query_entropy  •  dst_port_entropy  •  iat_coeff_var",
    size=12, color=INK, bold=True, font=FONT_MONO,
)


# ==============================================================================
# SLIDE 7: EVALUATION & Q&A
# ==============================================================================
s7 = new_slide()
add_header(
    s7, 7, "EVALUATION",
    "Test results & honest engineering",
    "Verified across 1,688 unseen test flows and 5 automated pipeline tests.",
)

add_rect(s7, 0.55, 1.9, 5.95, 2.0, fill=CARD_BG, border=LINE, rounded=True)
add_rect(s7, 0.55, 1.9, 5.95, 0.07, fill=PINE, border=None)
add_text(s7, 0.8, 2.1, 5.4, 0.25, "PRECISION@50 & RECALL", size=10, color=PINE, bold=True, font=FONT_MONO)
add_text(s7, 0.8, 2.45, 5.4, 0.72, "1.0000", size=40, color=PINE, bold=True, font=FONT_SERIF)
add_text(s7, 0.8, 3.25, 5.4, 0.35, "1,688 unseen test flows", size=11.5, color=MUTED, font=FONT_MONO)

add_rect(s7, 6.83, 1.9, 5.95, 2.0, fill=CARD_BG, border=LINE, rounded=True)
add_rect(s7, 6.83, 1.9, 5.95, 0.07, fill=COPPER, border=None)
add_text(s7, 7.08, 2.1, 5.4, 0.25, "FALSE POSITIVE RATE", size=10, color=COPPER, bold=True, font=FONT_MONO)
add_text(s7, 7.08, 2.45, 5.4, 0.72, "0.000%", size=40, color=COPPER, bold=True, font=FONT_SERIF)
add_text(s7, 7.08, 3.25, 5.4, 0.35, "0 false alarms  •  5 / 5 unit tests PASS", size=11.5, color=MUTED, font=FONT_MONO)

add_rect(s7, 0.55, 4.18, 12.23, 2.75, fill=CARD_BG, border=LINE, rounded=True)
add_text(s7, 0.8, 4.35, 11.7, 0.25, "KEY EVALUATOR Q&A", size=10, color=COPPER, bold=True, font=FONT_MONO)

add_rect(s7, 0.8, 4.72, 11.73, 0.95, fill=BG_MAIN, border=LINE, rounded=True)
add_text(s7, 0.96, 4.8, 11.4, 0.28, "Q: Why 1.0000 on the test split? What about noisy real fiber?", size=12.5, color=INK, bold=True)
add_text(s7, 0.96, 5.12, 11.4, 0.45, "Synthetic classes separate cleanly without TTL shortcuts; on noisy fiber, calibrated Precision@K keeps analyst alerts accurate.", size=11, color=MUTED)

add_rect(s7, 0.8, 5.8, 11.73, 0.95, fill=BG_MAIN, border=LINE, rounded=True)
add_text(s7, 0.96, 5.88, 11.4, 0.28, "Q: How do you prove zero data is sent back?", size=12.5, color=INK, bold=True)
add_text(s7, 0.96, 6.2, 11.4, 0.45, "DiodeGuard enforces TX = 0 Bytes on every packet and blocks outbound calls (verified in automated unit tests).", size=11, color=MUTED)


# ==============================================================================
# SLIDE 8: CONCLUSION
# ==============================================================================
s8 = new_slide()
add_header(
    s8, 8, "CONCLUSION",
    "What DIODE SHIELD delivers",
    "One-way safety, 42 forward signals, and clear explanations in one offline system.",
)

for i, (num, title, desc) in enumerate([
    ("01", "Zero-TX Ingest", "Read-only .pcap decoding with strict 0-byte return lock."),
    ("02", "42 Forward Features", "5-tuple flows, Shannon entropies, DNS NLP & beacon timing."),
    ("03", "Calibrated Hybrid AI", "GBDT + Isolation Forest scoring 1.0000 Precision@50."),
    ("04", "Minimal Web & Console", "Mobile-ready 2-phase UI with live scenarios & .pcap upload."),
]):
    col = i % 2
    row = i // 2
    cx = 0.55 + col * 6.28
    cy = 1.92 + row * 1.92
    add_rect(s8, cx, cy, 5.95, 1.68, fill=CARD_BG, border=LINE, rounded=True)
    add_text(s8, cx + 0.24, cy + 0.22, 0.65, 0.45, num, size=24, color=PINE, bold=True, font=FONT_MONO)
    add_text(s8, cx + 0.95, cy + 0.26, 4.75, 0.36, title, size=15.5, color=INK, bold=True)
    add_text(s8, cx + 0.95, cy + 0.72, 4.75, 0.75, desc, size=12, color=MUTED)

add_rect(s8, 0.55, 6.02, 12.23, 0.94, fill=PINE, border=None, rounded=True)
add_text(s8, 0.8, 6.14, 11.7, 0.22, "KEY TAKEAWAY", size=9.5, color=PINE_LIGHT, bold=True, font=FONT_MONO)
add_text(
    s8, 0.8, 6.4, 11.7, 0.4,
    "Turning blind one-way optical taps into clear, verifiable threat intelligence — with zero bytes sent back.",
    size=12.5, color=WHITE, bold=True,
)

prs.save(OUT_PATH)
print(f"Minimal presentation saved: {OUT_PATH} ({len(prs.slides)} slides)")

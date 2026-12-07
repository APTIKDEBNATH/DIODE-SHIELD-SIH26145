# Project SIH26145: AI-Based Detection of Cyber Threats in Unidirectional IP Traffic

> **Smart India Hackathon (SIH)**  
> **Organization:** National Technical Research Organisation (NTRO)  
> **Theme:** Blockchain & Cybersecurity  
> **Problem Statement ID:** 26145 / SIH26145  

---

## 📌 Executive Summary

Critical-infrastructure operators (defense systems, nuclear facilities, power grids, and intelligence enclaves) monitor their high-security networks using **Hardware Data Diodes** or **Passive Optical Taps**. These mechanisms allow network traffic to flow **strictly in one direction** into an isolated monitoring enclave.

### The Problem
Traditional intrusion detection systems (Snort, Suricata, Bro/Zeek defaults, and classical ML models) break in this environment because:
1. They expect **bidirectional TCP handshakes** (`SYN` -> `SYN-ACK` -> `ACK`), round-trip times, and reverse-path responses.
2. In unidirectional traffic, all reverse-path metrics are non-existent, causing state-table memory exhaustion or massive false-positive spikes.
3. The monitoring enclave has **zero return path** to send active probes, complete handshakes, or push inline blocking rules.
4. Over 90% of traffic is encrypted (TLS 1.3, QUIC, DoH), rendering plaintext Deep Packet Inspection (DPI) useless.

### The Solution
An end-to-end, high-performance **AI/ML-driven threat detection pipeline** designed specifically for unidirectional IP metadata:
- **Zero-Return-Path Compliant Ingestion:** Operates exclusively on incoming packet streams without emitting a single byte back onto the capture interface.
- **Unidirectional Flow & Feature Extraction Engine:** Tracks 5-tuples with rolling window timeouts, extracting 42 strictly forward-direction features (IAT statistics, packet length distributions, Shannon entropy, TCP flag histograms, and TLS/DNS metadata).
- **Hybrid Multi-Tiered AI Core:** Combines fast-path deterministic rules, multi-class XGBoost/LightGBM classifiers, Isolation Forest for zero-day anomalies, Autocorrelation/FFT for jittered C2 beaconing, and NLP for DGA/DNS tunneling.
- **Explainable AI (XAI) & MITRE ATT&CK Mapping:** TreeSHAP feature attributions and MITRE enterprise tactic mapping for every alert.
- **Real-Time SOC Console:** WebSockets-powered React/TypeScript dashboard displaying line-rate telemetry, active threat gauges, and scenario replay controls.

---

## 📖 Detailed Research & Technical Documentation

For the comprehensive 10-section research paper, mathematical formulations, threat modeling, architecture diagrams, and 25-day execution roadmap, see:
- [SIH26145 Detailed Research Report & Workflow](file:///c:/Users/akdeb/Desktop/experiments/SIH26145/SIH26145_RESEARCH_AND_WORKFLOW_REPORT.md)

---

## 🎯 Target Threat Scenarios Covered

1. **Volumetric & Protocol DDoS:** TCP SYN Floods, UDP Storms, and Spoofed-Source Floods.
2. **Slowloris & Low-Rate DoS:** Incomplete HTTP request headers holding server threads open.
3. **Botnet C2 Beaconing:** Periodic heartbeats to Command & Control servers (with sleep jitter).
4. **Domain Generation Algorithms (DGA):** High-entropy pseudo-random domain query resolution.
5. **DNS Tunnelling & Exfiltration:** Base64/Hex data exfiltration via TXT/NULL DNS queries.
6. **Encrypted Malware Profiling:** Metadata profiling of TLS/QUIC handshakes (JA3/JA4 fingerprints) with zero decryption.
7. **Reconnaissance & Port Scanning:** Horizontal network sweeps, vertical port scanning, stealth FIN/NULL scans.
8. **Large-Scale Data Exfiltration:** Long-lived egress bursts and anomalous outbound byte volumes.

---

## 🏗️ Architecture Blueprint

```text
[ Hardware Data Diode / Optical Tap ]
                  │
                  ▼ (Strictly One-Way Physical Ingress)
┌────────────────────────────────────────────────────────┐
│  Layer 1: Promiscuous Read-Only Ingress (AF_PACKET)   │
└─────────────────────────┬──────────────────────────────┘
                          │
┌─────────────────────────▼──────────────────────────────┐
│  Layer 2: 5-Tuple Unidirectional Flow Aggregator      │
└─────────────────────────┬──────────────────────────────┘
                          │
┌─────────────────────────▼──────────────────────────────┐
│  Layer 3: Feature Engineering (42 Forward Features)   │
│  - IAT Mean/Variance/Skew     - Shannon Entropy        │
│  - Packet Size Distributions  - TLS Handshake Metadata │
└─────────────────────────┬──────────────────────────────┘
                          │
┌─────────────────────────▼──────────────────────────────┐
│  Layer 4: Multi-Tiered AI/ML Detection Engine          │
│  - Tier 1: Fast-Path Deterministic Rules               │
│  - Tier 2: Multi-Class Classifier (XGBoost)            │
│  - Tier 3: Zero-Day Anomaly Scorer (Isolation Forest)  │
│  - Tier 4: Time-Series Periodicity (Autocorr / FFT)    │
│  - Tier 5: DNS & DGA NLP Analyzer                      │
└─────────────────────────┬──────────────────────────────┘
                          │
┌─────────────────────────▼──────────────────────────────┐
│  Layer 5: Explainability (SHAP) & MITRE ATT&CK         │
└─────────────────────────┬──────────────────────────────┘
                          │ (WebSockets Streaming)
┌─────────────────────────▼──────────────────────────────┐
│  Layer 6: Real-Time SOC Visual Dashboard (React/TS)    │
└────────────────────────────────────────────────────────┘
```

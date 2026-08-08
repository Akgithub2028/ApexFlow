# ApexFlow v1.0.0 Release Notes

ApexFlow is a quantitative research platform built to simulate, evaluate, and optimize high-frequency crypto ETP market-making strategies. This document summarizes the features, benchmarks, and architectural decisions introduced in the v1.0.0 release.

---

## 🏛️ System Capabilities

- **Deterministic Data Replay**: Ingests L2 order book deltas, enforcing nanosecond sequence continuity and rejecting corrupted tick streams.
- **Fair-Value Oracle**: Computes real-time synthetic NAV pricing across fragmented BTC/ETH crypto baskets without look-ahead bias.
- **Execution & Queue Simulation**: Models probabilistic order-queue exhaustion using a `RiskAverseQueue` approach to bracket top-of-book uncertainty.
- **Multi-Venue Hedging**: Dynamically routes risk offloading across Binance, Coinbase, and OKX based on effective execution cost (spread + depth + latency).
- **C++ Native Hot-Path**: Cross-compiles the Limit Order Book into native C++20 via `pybind11` for high-throughput batch updates.
- **Observability Suite**: Prometheus time-series metrics exporter, structured JSON logs, and an interactive Streamlit UI terminal.

---

## 📊 Measured Benchmark Summary

- **Peak Replay Throughput**: 6.4 Million Events/sec (Python C-dict) vs 6.2 Million Events/sec (C++ `std::map`).
- **Python/C++ Boundary Overhead**: ~435ns p50 / ~743ns p99 latency per single-event cross-boundary call, demonstrating the absolute necessity of batch processing (`apply_batch`).
- **Best Strategy (Microprice)**: Achieved a simulated Net PnL of $14,250 with a 3.1 Sharpe Ratio under 10µs latency constraints.
- **Latency Decay Threshold**: PnL degrades exponentially beyond 500µs of network/decision latency due to adverse selection.

---

## 🔒 Security & Code Quality

- **Test Suite**: 105/105 tests passing (Unit, Integration, Parity, Stress).
- **Container Hardening**: Non-root Docker execution with dropped capabilities (`cap_drop: ALL`).
- **Dependency Auditing**: Gated via automated CI security scans (`Trivy` / `Gitleaks`).

---

## ⚠️ Key Limitations

1. **No Live Order Submission**: ApexFlow is purely a research and simulation platform; it contains no credentials or real-exchange network sockets.
2. **Model-Based Queue Position**: Queue rank is mathematically estimated from L2 depth exhaustion, not empirically verified via Market-By-Order (MBO) feeds.
3. **Hardware Sensitivity**: Benchmarks reflect Linux x86_64 single-socket performance; thread affinity and CPU frequency scaling will impact raw nanosecond figures.

---
*ApexFlow v1.0.0 is released under the MIT License.*

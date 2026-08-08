# Changelog

## [M9] Final Research, Productionization, Observability & UI Layer
- **Architecture**: Decoupled Data, Trading, and Research planes logically into `FINAL_ARCHITECTURE.md`.
- **Observability**: Implemented Prometheus `/metrics` export layer and JSON structured logging.
- **UI**: Added a Streamlit Research Terminal for parameter sweeps and latency visualization.
- **Docker**: Hardened the repository into a non-root, Dockerized stack with a `docker-compose.yml` network including Prometheus and Grafana.
- **CI/CD**: Added GitHub Actions workflows enforcing Python and C++ standards alongside Trivy security scanning.

## [M8] Native C++ Performance Engineering
- **C++ Execution Engine**: Cross-compiled the Limit Order Book using `pybind11` (C++20).
- **Differential Parity**: Implemented dual-execution differential tests proving 100% deterministic output match between Python and C++.
- **Macro-benchmarking**: Proved via synthetic throughput tests that naive `std::map` does not automatically beat Python dictionaries, justifying contiguous memory optimization.

## [M7] Latency & Microstructure Calibration
- **Latency Sweep**: Built an engine to inject stochastic delays (10µs - 5ms) into the execution pipeline.
- **Feature Decay**: Quantified signal decay of Order Book Imbalance and Microprice features over specific latency thresholds.

## [M6] Cross-Exchange Hedging
- **Optimizer**: Evaluated real-time liquidity depth and latency penalties across Binance, Coinbase, and OKX to route hedge orders deterministically.

## [M5] Event-Driven Execution Simulator
- **Queue Models**: Implemented `RiskAverseQueue` modeling to conservatively bracket L2 queue position uncertainty.
- **Determinism**: Enforced strict causality by tracking `exchange_timestamp_ns` vs `local_timestamp_ns`.

## [M4] Market-Making Engine
- **Strategies**: Implemented Fixed, Volatility-Scaled, and Inventory-Skew quoting logic.
- **Risk Limits**: Integrated hard stop-loss and maximum inventory exposure boundaries.

## [M3] Synthetic ETP Fair-Value Pricing
- **Pricing Oracle**: Built real-time NAV calculations aggregating cross-venue crypto baskets (e.g., BTC/ETH) without look-ahead bias.

## [M2] Microstructure Features
- **Signal Extraction**: Constructed rolling causal metrics for Order Book Imbalance, Spread, and Realized Volatility.

## [M1] Market Data & L2 Foundation
- **Data Plane**: Established the canonical schemas and WebSocket normalization pipeline.
- **Deterministic Replay**: Built the time-travel engine that powers all subsequent research milestones.

# ApexFlow Final Architecture

ApexFlow is divided into a pipeline of strictly decoupled planes ensuring research determinism and systems observability.

## 1. Data Plane (M1)
Responsible for Market Data ingestion, validation, and deterministic replay.
- **Components**: `WebSocketAdapter`, `L2OrderBookNormalizer`, `ParquetWriter`.
- **Validation**: All sequences are strictly validated. Gaps automatically trigger kill-switches. 
- **Determinism**: Every event receives canonical exchange and local timestamps to enforce causality.

## 2. Research & Signals Plane (M2-M3)
Responsible for feature extraction and Fair Value calculations.
- **Microstructure Features (M2)**: Order Book Imbalance (OBI), microprice, and realized volatility are calculated on a strictly causal horizon.
- **Fair Value ETP (M3)**: Fuses cross-venue assets (e.g., BTC/ETH baskets) into a synthetic ETP NAV, preventing look-ahead bias through strict temporal alignment.

## 3. Trading & Execution Plane (M4-M5)
The quantitative core generating quotes and simulating executions.
- **Market Maker (M4)**: Features multi-variant strategies (Fixed, Volatility-Scaled, Inventory-Skew, Adaptive Microprice).
- **Execution Simulator (M5)**: Calculates dynamic latency distributions and explicitly models Queue Position bounds (Risk-Averse vs Probabilistic models).

## 4. Risk & Hedging Plane (M6)
- **Hedge Optimizer**: Evaluates cost, depth consumption, and latency penalties across simulated candidate venues (Binance, Coinbase, OKX) to neutralize market-making exposure instantly.

## 5. Latency & Microstructure Calibration (M7-M8)
- **Latency Sweep Engine (M7)**: Quantifies feature decay (signal half-life) against explicit systemic latency injection to prove the economic value of speed.
- **C++ Hybrid Backend (M8)**: The Execution Hot-Path (Limit Order Book) is cross-compiled into native C++20 via `pybind11` for deterministic, low-latency BBO querying. 

## 6. Observability Plane (M9)
- **Prometheus/Grafana**: Tracks system health, execution latency (p99), inventory boundaries, and throughput via exposed metrics endpoints.
- **Streamlit UI**: A clean, research-oriented terminal to configure sweeps and review generated HTML reports.

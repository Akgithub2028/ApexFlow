# ApexFlow M1 - Market Data & Order Book Architecture

This document describes the architectural foundation for Milestone 1 of the ApexFlow Engine, focusing purely on deterministic limit order book reconstruction and market data persistence.

## Architecture Diagram

```mermaid
flowchart TD
    A[Binance WebSocket / depth] -->|Raw JSON| B(BinanceSpotAdapter)
    B -->|REST Snapshot /api/v3/depth| C{Sequence Sync & Buffer}
    C -->|Canonical MarketEvent| D(Event Bus / Generator)
    D --> E(OrderBook Engine)
    D --> F(Parquet Writer)
    F --> G[data/raw/.../events.parquet]
    G --> H(Replay Engine)
    H --> I(OrderBook Engine)
    G --> J(Validation Engine)
```

## Canonical Event Model

To maintain strict determinism, we abstract exchange-specific JSON into a strongly typed `MarketEvent`.
- **Prices and Quantities** are scaled to integers (e.g., ticks and lots) to avoid floating-point errors.
- **Timestamps**: We preserve both `exchange_timestamp_ns` and `receive_timestamp_ns`.
- **Sequence IDs**: `first_update_id` and `last_update_id` are strictly enforced.

## Order Book Reconstruction

The order book is maintained locally as a dictionary-based L2 limit order book (`src/apexflow/orderbook/book.py`).
- Requires an initial `EventType.SNAPSHOT`.
- Validates sequence continuity: `new_first_id == previous_last_id + 1`.
- If a sequence gap, crossed book, negative quantity, or any anomaly is detected, the book transitions to an `is_valid = False` state. It never silently recovers without a new snapshot.

## Data Persistence & Validation

All events are streamed to Parquet files partitioned by exchange, symbol, and date.
A Polars-based `ValidationEngine` checks these historical files for:
- Missing sequence IDs
- Negative latency
- Duplicate events
- Crossed order books (via Replay Engine)

## Replay Architecture

The `ReplayEngine` loads parquet files and regenerates `MarketEvent` instances sequentially, feeding them exactly into the `OrderBook` logic as if they were live. This ensures mathematical equivalence between live-paper trading and historical backtesting.

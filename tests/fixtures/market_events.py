import pytest
from apexflow.core.events import MarketEvent, EventType, PriceLevel

@pytest.fixture
def sample_snapshot_event():
    return MarketEvent(
        exchange="binance",
        symbol="BTCUSDT",
        event_type=EventType.SNAPSHOT,
        exchange_timestamp_ns=1000000,
        receive_timestamp_ns=1000500,
        first_update_id=1,
        last_update_id=1,
        bids=[PriceLevel(price_ticks=5000000, qty_lots=100000)],
        asks=[PriceLevel(price_ticks=5001000, qty_lots=100000)]
    )

@pytest.fixture
def sample_delta_events():
    events = []
    for i in range(1, 10):
        events.append(MarketEvent(
            exchange="binance",
            symbol="BTCUSDT",
            event_type=EventType.DELTA,
            exchange_timestamp_ns=1000000 + i * 1000,
            receive_timestamp_ns=1000500 + i * 1000,
            first_update_id=i + 1,
            last_update_id=i + 1,
            bids=[PriceLevel(price_ticks=5000000 + i * 10, qty_lots=50000)],
            asks=[PriceLevel(price_ticks=5001000 + i * 10, qty_lots=50000)]
        ))
    return events

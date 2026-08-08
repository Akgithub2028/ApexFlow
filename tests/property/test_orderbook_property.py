import pytest
from hypothesis import given, strategies as st
from apexflow.core.events import MarketEvent, EventType, PriceLevel
from apexflow.orderbook.book import OrderBook

@st.composite
def price_levels(draw, min_price=1, max_price=10000000):
    price = draw(st.integers(min_value=min_price, max_value=max_price))
    quantity = draw(st.integers(min_value=0, max_value=1000000))
    return PriceLevel(price=price, quantity=quantity)

@st.composite
def snapshot_events(draw):
    bids_prices = draw(st.lists(st.integers(1, 500000), min_size=1, max_size=10, unique=True))
    asks_prices = draw(st.lists(st.integers(500001, 1000000), min_size=1, max_size=10, unique=True))
    
    bids = [PriceLevel(p, draw(st.integers(1, 10000))) for p in bids_prices]
    asks = [PriceLevel(p, draw(st.integers(1, 10000))) for p in asks_prices]
    
    return MarketEvent(
        exchange="binance",
        symbol="BTCUSDT",
        event_type=EventType.SNAPSHOT,
        exchange_timestamp_ns=1000,
        receive_timestamp_ns=1000,
        first_update_id=1,
        last_update_id=1,
        bids=bids,
        asks=asks
    )

@given(snapshot=snapshot_events())
def test_valid_snapshot_never_crosses(snapshot):
    ob = OrderBook("BTCUSDT")
    ob.apply_snapshot(snapshot)
    
    assert ob.is_valid
    bb = ob.best_bid()
    ba = ob.best_ask()
    if bb is not None and ba is not None:
        assert bb < ba

@given(snapshot=snapshot_events())
def test_applying_identical_snapshot_is_idempotent(snapshot):
    ob1 = OrderBook("BTCUSDT")
    ob1.apply_snapshot(snapshot)
    
    ob2 = OrderBook("BTCUSDT")
    ob2.apply_snapshot(snapshot)
    # Apply identical snapshot again
    ob2.apply_snapshot(snapshot)
    
    assert ob1.bids == ob2.bids
    assert ob1.asks == ob2.asks

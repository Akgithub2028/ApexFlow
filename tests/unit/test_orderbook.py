import pytest
from apexflow.core.events import MarketEvent, EventType, PriceLevel
from apexflow.orderbook.book import OrderBook, OrderBookStateError, OrderBookSequenceError

def create_snapshot() -> MarketEvent:
    return MarketEvent(
        exchange="binance",
        symbol="BTCUSDT",
        event_type=EventType.SNAPSHOT,
        exchange_timestamp_ns=1000,
        receive_timestamp_ns=1050,
        first_update_id=100,
        last_update_id=100,
        bids=[PriceLevel(price=5000000, quantity=100000), PriceLevel(price=4999000, quantity=50000)],
        asks=[PriceLevel(price=5001000, quantity=200000), PriceLevel(price=5002000, quantity=150000)]
    )

def test_apply_snapshot():
    ob = OrderBook("BTCUSDT")
    snap = create_snapshot()
    ob.apply_snapshot(snap)
    
    assert ob.is_valid
    assert ob.last_update_id == 100
    assert ob.best_bid() == 5000000
    assert ob.best_ask() == 5001000
    assert ob.mid_price() == 5000500.0
    assert ob.spread() == 1000
    
    bids, asks = ob.depth(1)
    assert bids == [(5000000, 100000)]
    assert asks == [(5001000, 200000)]

def test_apply_valid_delta():
    ob = OrderBook("BTCUSDT")
    ob.apply_snapshot(create_snapshot())
    
    delta = MarketEvent(
        exchange="binance",
        symbol="BTCUSDT",
        event_type=EventType.DELTA,
        exchange_timestamp_ns=1100,
        receive_timestamp_ns=1150,
        first_update_id=101,
        last_update_id=105,
        bids=[PriceLevel(price=5000000, quantity=0), PriceLevel(price=5000500, quantity=50000)],
        asks=[PriceLevel(price=5001000, quantity=250000)]
    )
    ob.apply_delta(delta)
    
    assert ob.is_valid
    assert ob.last_update_id == 105
    assert ob.best_bid() == 5000500
    assert ob.best_ask() == 5001000
    assert ob.bids.get(5000000) is None

def test_sequence_gap_detection():
    ob = OrderBook("BTCUSDT")
    ob.apply_snapshot(create_snapshot()) # last_update_id = 100
    
    delta = MarketEvent(
        exchange="binance",
        symbol="BTCUSDT",
        event_type=EventType.DELTA,
        exchange_timestamp_ns=1100,
        receive_timestamp_ns=1150,
        first_update_id=102, # Sequence gap, expected 101
        last_update_id=105,
        bids=[],
        asks=[]
    )
    
    with pytest.raises(OrderBookSequenceError):
        ob.apply_delta(delta)
        
    assert not ob.is_valid

def test_crossed_book_detection():
    ob = OrderBook("BTCUSDT")
    ob.apply_snapshot(create_snapshot()) # best ask is 5001000
    
    delta = MarketEvent(
        exchange="binance",
        symbol="BTCUSDT",
        event_type=EventType.DELTA,
        exchange_timestamp_ns=1100,
        receive_timestamp_ns=1150,
        first_update_id=101,
        last_update_id=101,
        bids=[PriceLevel(price=5001500, quantity=100000)], # Crosses best ask
        asks=[]
    )
    
    with pytest.raises(OrderBookStateError):
        ob.apply_delta(delta)
        
    assert not ob.is_valid

def test_negative_quantity():
    ob = OrderBook("BTCUSDT")
    ob.apply_snapshot(create_snapshot())
    
    delta = MarketEvent(
        exchange="binance",
        symbol="BTCUSDT",
        event_type=EventType.DELTA,
        exchange_timestamp_ns=1100,
        receive_timestamp_ns=1150,
        first_update_id=101,
        last_update_id=101,
        bids=[PriceLevel(price=5000000, quantity=-10)],
        asks=[]
    )
    
    with pytest.raises(OrderBookStateError):
        ob.apply_delta(delta)

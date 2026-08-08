import time
import pytest
from apexflow.core.events import MarketEvent, EventType, PriceLevel
from apexflow.orderbook.book import OrderBook

def generate_synthetic_updates(count: int) -> list[MarketEvent]:
    events = []
    events.append(MarketEvent(
        exchange="binance",
        symbol="BTCUSDT",
        event_type=EventType.SNAPSHOT,
        exchange_timestamp_ns=1000,
        receive_timestamp_ns=1000,
        first_update_id=1,
        last_update_id=1,
        bids=[PriceLevel(5000000, 100000)],
        asks=[PriceLevel(5001000, 100000)]
    ))
    
    for i in range(2, count + 2):
        price = 5000000 + (i % 100) * 10  
        events.append(MarketEvent(
            exchange="binance",
            symbol="BTCUSDT",
            event_type=EventType.DELTA,
            exchange_timestamp_ns=1000 + i,
            receive_timestamp_ns=1000 + i,
            first_update_id=i,
            last_update_id=i,
            bids=[PriceLevel(price, 50000)],
            asks=[]
        ))
    return events

def test_performance_benchmark():
    count = 1_000_000
    events = generate_synthetic_updates(count)
    
    ob = OrderBook("BTCUSDT")
    ob.apply_snapshot(events[0])
    
    start = time.time()
    for event in events[1:]:
        ob.apply_delta(event)
    end = time.time()
    
    duration = end - start
    events_per_sec = count / duration
    
    print(f"\nProcessed {count} L2 updates in {duration:.4f} seconds")
    print(f"Throughput: {events_per_sec:,.0f} events/sec")
    print(f"Average latency per update: {(duration / count) * 1e6:.2f} microseconds")
    
    assert ob.is_valid

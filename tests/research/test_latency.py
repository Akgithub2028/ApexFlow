import pytest
from apexflow.research.latency.models import LatencyBudget, LatencySimulator

def test_latency_monotonicity():
    budget = LatencyBudget(10_000, 5_000, 10_000, 10_000)
    sim = LatencySimulator(budget, jitter_pct=0.5, seed=42)
    
    exchange_ts = 1000
    local_ts = sim.apply_feed_latency(exchange_ts)
    
    assert local_ts >= exchange_ts
    
def test_latency_jitter_bounds():
    budget = LatencyBudget(100, 100, 100, 100)
    sim = LatencySimulator(budget, jitter_pct=0.5, seed=123)
    
    for _ in range(100):
        lat = sim.sample_feed_latency()
        assert 50 <= lat <= 150

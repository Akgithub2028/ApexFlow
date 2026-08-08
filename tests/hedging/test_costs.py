import pytest
from apexflow.hedging.costs.calculator import CostCalculator
from apexflow.hedging.venues.market_state import VenueMarketState
from apexflow.hedging.models import Urgency

def get_base_state(spread=10.0, depth=5.0, latency=10_000_000, vol=0.01):
    return VenueMarketState(
        venue="BINANCE",
        instrument="BTC_SPOT",
        timestamp_exchange_ns=1000,
        timestamp_local_ns=1000,
        best_bid=50000.0,
        best_ask=50000.0 + spread,
        bid_depth=depth,
        ask_depth=depth,
        maker_fee=0.0,
        taker_fee=0.0005,
        expected_latency_ns=latency,
        realized_volatility=vol
    )

def test_cost_calculator_buy():
    calc = CostCalculator()
    state = get_base_state(spread=10.0, depth=5.0)
    
    # Buy 2.5 BTC. Depth is 5.0. Ratio is 0.5.
    # Max slippage = spread * ratio = 10 * 0.5 = 5.0
    # Avg slippage = 2.5
    # Target price = best ask = 50010.0
    # Execution price = 50012.5
    
    cost = calc.calculate_expected_cost(
        state=state, quantity=2.5, side="BUY", urgency=Urgency.NORMAL, reference_price=50005.0
    )
    
    assert cost is not None
    assert cost.execution_price == 50012.5
    assert cost.price_cost == 50012.5 - 50005.0
    assert cost.slippage_cost == 2.5
    
    notional = 50012.5 * 2.5
    assert cost.fee_cost == (notional * 0.0005) / 2.5

def test_cost_calculator_insufficient_depth():
    calc = CostCalculator()
    state = get_base_state(depth=2.0)
    
    cost = calc.calculate_expected_cost(
        state=state, quantity=2.5, side="BUY", urgency=Urgency.NORMAL, reference_price=50005.0
    )
    
    assert cost is None # Should reject because qty > depth

def test_latency_penalty():
    calc = CostCalculator()
    state1 = get_base_state(latency=10_000_000, vol=0.01) # 10ms
    state2 = get_base_state(latency=100_000_000, vol=0.01) # 100ms
    
    cost1 = calc.calculate_expected_cost(state1, 1.0, "BUY", Urgency.NORMAL, 50000.0)
    cost2 = calc.calculate_expected_cost(state2, 1.0, "BUY", Urgency.NORMAL, 50000.0)
    
    assert cost2.latency_penalty > cost1.latency_penalty
    assert cost2.total_cost > cost1.total_cost

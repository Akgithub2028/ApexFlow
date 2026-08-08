import pytest
from apexflow.hedging.models import HedgeRequirement, Urgency
from apexflow.hedging.venues.market_state import VenueMarketState, VenueHealth, VenueHealthStatus
from apexflow.hedging.costs.calculator import CostCalculator
from apexflow.hedging.optimizer.single import SingleVenueOptimizer
from apexflow.hedging.optimizer.split import SplitVenueOptimizer

def get_state(venue, price, depth, latency):
    return VenueMarketState(
        venue=venue,
        instrument="BTC_SPOT",
        timestamp_exchange_ns=1000,
        timestamp_local_ns=1000,
        best_bid=price,
        best_ask=price + 10.0,
        bid_depth=depth,
        ask_depth=depth,
        maker_fee=0.0,
        taker_fee=0.0005,
        expected_latency_ns=latency,
        realized_volatility=0.01
    )
    
def get_health():
    return VenueHealth(status=VenueHealthStatus.HEALTHY, data_age_ns=0)

def test_single_venue_optimizer():
    # Venue A: Cheap but low depth
    state_a = get_state("A", 50000.0, 2.0, 10_000_000)
    # Venue B: Expensive but high depth
    state_b = get_state("B", 50005.0, 20.0, 10_000_000)
    
    states = {"A": state_a, "B": state_b}
    healths = {"A": get_health(), "B": get_health()}
    
    calc = CostCalculator()
    opt = SingleVenueOptimizer(calc)
    
    # Requirement: 1 BTC (Small order) -> A should win
    req_small = HedgeRequirement("H1", 1000, "BTC", -1.0, 0.0, Urgency.NORMAL)
    plan_small = opt.optimize(req_small, states, healths, 50000.0)
    
    assert plan_small is not None
    assert plan_small.allocations[0].venue == "A"
    
    # Requirement: 10 BTC (Large order) -> A fails (depth = 2.0), B should win
    req_large = HedgeRequirement("H2", 1000, "BTC", -10.0, 0.0, Urgency.NORMAL)
    plan_large = opt.optimize(req_large, states, healths, 50000.0)
    
    assert plan_large is not None
    assert plan_large.allocations[0].venue == "B"

def test_stale_venue_rejected():
    state_a = get_state("A", 50000.0, 20.0, 10_000_000)
    health_a = VenueHealth(status=VenueHealthStatus.STALE, data_age_ns=10_000_000_000)
    
    states = {"A": state_a}
    healths = {"A": health_a}
    
    calc = CostCalculator()
    opt = SingleVenueOptimizer(calc)
    
    req = HedgeRequirement("H1", 1000, "BTC", -1.0, 0.0, Urgency.NORMAL)
    plan = opt.optimize(req, states, healths, 50000.0)
    
    assert plan is None

def test_split_venue_optimizer():
    state_a = get_state("A", 50000.0, 5.0, 10_000_000)
    state_b = get_state("B", 50000.0, 5.0, 10_000_000)
    
    states = {"A": state_a, "B": state_b}
    healths = {"A": get_health(), "B": get_health()}
    
    calc = CostCalculator(risk_weight=100.0) # High risk penalty for depth consumption
    opt = SplitVenueOptimizer(calc)
    
    # Need 4 BTC.
    # Single venue: 4/5 = 80% consumption -> high risk penalty + high slippage
    # Split venue: 2/5 = 40% consumption on each -> lower penalty + lower slippage
    req = HedgeRequirement("H1", 1000, "BTC", -4.0, 0.0, Urgency.NORMAL)
    plan = opt.optimize(req, states, healths, 50000.0)
    
    assert plan is not None
    assert len(plan.allocations) == 2
    assert plan.allocations[0].quantity == 2.0
    assert plan.allocations[1].quantity == 2.0

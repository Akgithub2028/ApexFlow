import pytest
from apexflow.market_making.models import MarketState
from apexflow.market_making.pricing import PricingUtility
from apexflow.market_making.inventory.controller import InventoryController
from apexflow.market_making.strategies.fixed_spread import FixedSpreadStrategy
from apexflow.market_making.strategies.inventory_skew import InventorySkewStrategy
from apexflow.market_making.strategies.adaptive import AdaptiveMarketMaker

@pytest.fixture
def base_state():
    return MarketState(
        timestamp_ns=1000,
        mid_price=50000.0,
        microprice=50000.0,
        best_bid=49990.0,
        best_ask=50010.0,
        spread=20.0,
        spread_bps=4.0,
        fair_value=50000.0,
        inventory=0.0
    )

@pytest.fixture
def pricing():
    return PricingUtility(tick_size=0.1, lot_size=0.01, min_order_size=0.01)

@pytest.fixture
def inventory():
    return InventoryController(target_inventory=0.0, max_inventory=10.0)

def test_fixed_spread_strategy(base_state, pricing, inventory):
    config = {"base_spread_bps": 10.0, "base_order_size": 1.0}
    strategy = FixedSpreadStrategy(config, pricing, inventory)
    strategy.update_market_state(base_state)
    
    quote = strategy.generate_quote()
    assert quote is not None
    assert quote.fair_value == 50000.0
    
    # 10 bps of 50000 = 50. Half spread = 25.
    assert quote.bid_price == 49975.0
    assert quote.ask_price == 50025.0
    assert quote.bid_size == 1.0
    assert quote.ask_size == 1.0
    assert quote.spread == 50.0

def test_inventory_skew_strategy_long(base_state, pricing, inventory):
    # Modify state to be long
    state = MarketState(
        timestamp_ns=1000, mid_price=50000.0, microprice=50000.0,
        best_bid=49990.0, best_ask=50010.0, spread=20.0, spread_bps=4.0,
        fair_value=50000.0, inventory=5.0 # 50% max long
    )
    
    config = {"base_spread_bps": 10.0, "base_order_size": 1.0, "gamma": 0.001}
    strategy = InventorySkewStrategy(config, pricing, inventory)
    strategy.update_market_state(state)
    
    quote = strategy.generate_quote()
    
    # Inventory ratio = 0.5. gamma = 0.001. rp_shift = -0.0005. 
    # RP = 50000 * 0.9995 = 49975.0
    assert quote.reservation_price == 49975.0
    
    # Half spread = 25
    assert quote.bid_price == 49950.0
    assert quote.ask_price == 50000.0
    
    # Size skew
    # bid_size = 1.0 * max(0, 1 - 0.5) = 0.5
    # ask_size = 1.0 * max(0, 1 + 0.5) = 1.5
    assert quote.bid_size == 0.5
    assert quote.ask_size == 1.5

def test_adaptive_strategy_zero_liquidity(base_state, pricing, inventory):
    state = MarketState(
        timestamp_ns=1000, mid_price=50000.0, microprice=50000.0,
        best_bid=49990.0, best_ask=50010.0, spread=20.0, spread_bps=4.0,
        fair_value=50000.0, inventory=0.0,
        bid_depth=0.1, ask_depth=0.1 # Very low depth
    )
    
    config = {
        "base_spread_bps": 10.0, "liquidity_coefficient": 10.0,
        "reference_depth": 10.0, "max_spread_bps": 100.0
    }
    strategy = AdaptiveMarketMaker(config, pricing, inventory)
    strategy.update_market_state(state)
    
    quote = strategy.generate_quote()
    
    # Total depth = 0.2. Ref = 10.0. Ratio = 50.
    # Penalty = 10.0 * min(10.0, 50) = 100 bps
    # Total spread = 10 + 100 = 110. Max spread cap = 100.
    assert quote.spread_bps == 100.0

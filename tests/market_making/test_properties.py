import pytest
from hypothesis import given, strategies as st
import math
from apexflow.market_making.models import MarketState
from apexflow.market_making.pricing import PricingUtility
from apexflow.market_making.inventory.controller import InventoryController
from apexflow.market_making.strategies.adaptive import AdaptiveMarketMaker

@given(
    fv=st.floats(min_value=1.0, max_value=100000.0, allow_nan=False, allow_infinity=False),
    inv=st.floats(min_value=-15.0, max_value=15.0, allow_nan=False, allow_infinity=False),
    micro=st.floats(min_value=1.0, max_value=100000.0, allow_nan=False, allow_infinity=False),
    obi=st.floats(min_value=-1.0, max_value=1.0, allow_nan=False, allow_infinity=False),
    vol=st.floats(min_value=0.0, max_value=0.1, allow_nan=False, allow_infinity=False),
    depth=st.floats(min_value=0.0, max_value=100.0, allow_nan=False, allow_infinity=False)
)
def test_adaptive_properties(fv, inv, micro, obi, vol, depth):
    state = MarketState(
        timestamp_ns=1000,
        mid_price=fv,
        microprice=micro,
        best_bid=fv-10,
        best_ask=fv+10,
        spread=20,
        spread_bps=20/fv*10000,
        fair_value=fv,
        inventory=inv,
        obi_5=obi,
        realized_volatility=vol,
        bid_depth=depth/2,
        ask_depth=depth/2
    )
    
    pricing = PricingUtility(tick_size=0.1, lot_size=0.01, min_order_size=0.01)
    inventory = InventoryController(target_inventory=0.0, max_inventory=10.0)
    
    config = {
        "base_spread_bps": 5.0,
        "min_spread_bps": 1.0,
        "max_spread_bps": 500.0,
        "base_order_size": 1.0,
        "gamma": 0.001,
        "microprice_coefficient": 0.1,
        "volatility_coefficient": 100.0,
        "obi_coefficient": 0.0005,
        "liquidity_coefficient": 1.0,
        "reference_depth": 10.0
    }
    
    strategy = AdaptiveMarketMaker(config, pricing, inventory)
    strategy.update_market_state(state)
    
    quote = strategy.generate_quote()
    
    assert quote is not None
    assert not math.isnan(quote.bid_price)
    assert not math.isnan(quote.ask_price)
    assert not math.isnan(quote.bid_size)
    assert not math.isnan(quote.ask_size)
    
    assert quote.bid_price < quote.ask_price
    assert quote.bid_size >= 0.0
    assert quote.ask_size >= 0.0
    
    # Precision bounds test
    bid_rem = round(quote.bid_price % 0.1, 5)
    assert bid_rem == 0.0 or bid_rem == 0.1

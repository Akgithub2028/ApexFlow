import pytest
from apexflow.market_making.models import Quote, QuoteDiagnostics, MarketState
from apexflow.market_making.risk.gate import RiskGate
from apexflow.market_making.inventory.controller import InventoryController

@pytest.fixture
def risk_gate():
    inv = InventoryController(target_inventory=0.0, max_inventory=10.0)
    return RiskGate(max_order_size=5.0, min_order_size=0.01, max_spread_bps=100.0, inventory_controller=inv)

def get_base_quote():
    return Quote(
        timestamp_ns=1000, strategy_id="test", fair_value=50000.0, reservation_price=50000.0,
        bid_price=49990.0, ask_price=50010.0, bid_size=1.0, ask_size=1.0,
        spread=20.0, spread_bps=4.0, inventory=0.0, diagnostics=QuoteDiagnostics()
    )

def get_base_state(inv=0.0):
    return MarketState(
        timestamp_ns=1000, mid_price=50000.0, microprice=50000.0, best_bid=49990.0, best_ask=50010.0,
        spread=20.0, spread_bps=4.0, fair_value=50000.0, inventory=inv
    )

def test_valid_quote(risk_gate):
    quote = get_base_quote()
    state = get_base_state()
    is_valid, reason = risk_gate.evaluate(quote, state)
    assert is_valid

def test_crossed_market(risk_gate):
    quote = get_base_quote()
    # Modify frozen dataclass for testing
    import dataclasses
    quote = dataclasses.replace(quote, bid_price=50020.0)
    state = get_base_state()
    is_valid, reason = risk_gate.evaluate(quote, state)
    assert not is_valid
    assert "Crossed" in reason

def test_max_spread(risk_gate):
    quote = get_base_quote()
    import dataclasses
    # 500 bps spread
    quote = dataclasses.replace(quote, bid_price=48000.0, ask_price=52000.0)
    state = get_base_state()
    is_valid, reason = risk_gate.evaluate(quote, state)
    assert not is_valid
    assert "exceeds limit" in reason

def test_inventory_breach_long(risk_gate):
    quote = get_base_quote()
    state = get_base_state(inv=10.0) # Max long
    is_valid, reason = risk_gate.evaluate(quote, state)
    assert not is_valid
    assert "cannot bid" in reason
    
    # If strategy provides 0 bid size, it should be valid
    import dataclasses
    quote_no_bid = dataclasses.replace(quote, bid_size=0.0)
    is_valid, reason = risk_gate.evaluate(quote_no_bid, state)
    assert is_valid

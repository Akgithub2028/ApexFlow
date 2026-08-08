import pytest
from apexflow.hedging.models import HedgeRequirement, Urgency

def test_sign_convention_long():
    req = HedgeRequirement("H1", 1000, "BTC", 10.0, 0.0, Urgency.NORMAL)
    assert req.required_quantity == 10.0
    assert req.side == "SELL"

def test_sign_convention_short():
    req = HedgeRequirement("H2", 1000, "BTC", -5.0, 0.0, Urgency.NORMAL)
    assert req.required_quantity == 5.0
    assert req.side == "BUY"
    
def test_sign_convention_partial():
    # Long 10, Target 5 -> Need to SELL 5
    req = HedgeRequirement("H3", 1000, "BTC", 10.0, 5.0, Urgency.NORMAL)
    assert req.required_quantity == 5.0
    assert req.side == "SELL"
    
    # Short 10, Target -5 -> Need to BUY 5
    req = HedgeRequirement("H4", 1000, "BTC", -10.0, -5.0, Urgency.NORMAL)
    assert req.required_quantity == 5.0
    assert req.side == "BUY"

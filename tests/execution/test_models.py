import pytest
from apexflow.execution.models import Order, OrderRequest, OrderState

def test_order_transitions():
    req = OrderRequest("O1", "test", "BTC", "BID", 50000.0, 1.0, 1000)
    order = Order(req)
    
    order.transition_to(OrderState.PENDING_ENTRY, 1000)
    assert order.state == OrderState.PENDING_ENTRY
    
    order.transition_to(OrderState.ACTIVE, 1000)
    assert order.state == OrderState.ACTIVE
    
    order.transition_to(OrderState.PARTIALLY_FILLED, 1000)
    assert order.state == OrderState.PARTIALLY_FILLED
    
    order.transition_to(OrderState.FILLED, 1000)
    assert order.state == OrderState.FILLED
    
    with pytest.raises(ValueError):
        order.transition_to(OrderState.CANCELLED, 1000)
        
def test_cancel_activation():
    req = OrderRequest("O1", "test", "BTC", "BID", 50000.0, 1.0, 1000)
    order = Order(req)
    order.transition_to(OrderState.PENDING_CANCEL, 1000)
    
    with pytest.raises(ValueError):
        order.transition_to(OrderState.ACTIVE, 1000)

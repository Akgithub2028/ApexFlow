import pytest
from apexflow.execution.models import OrderRequest, OrderState
from apexflow.execution.latency.constant import ConstantLatencyModel
from apexflow.execution.queue.risk_averse import RiskAverseQueue
from apexflow.execution.fees.model import FeeModel
from apexflow.execution.portfolio.accounting import PortfolioAccounting
from apexflow.execution.fills.engine import FillEngine
from apexflow.execution.engine import ExecutionSimulator
from apexflow.core.events import MarketEvent

@pytest.fixture
def simulator():
    latency = ConstantLatencyModel(entry_ns=1000, response_ns=1000)
    fee_model = FeeModel(maker_fee=0.0, taker_fee=0.0005)
    queue = RiskAverseQueue()
    fill_engine = FillEngine(fee_model, queue)
    portfolio = PortfolioAccounting(initial_capital=100000.0)
    
    return ExecutionSimulator(latency, fill_engine, portfolio)

def test_order_lifecycle(simulator):
    req = OrderRequest("O1", "test", "BTC", "BID", 50000.0, 1.0, 1000)
    order = simulator.submit_order(req, 1000)
    
    assert order.state == OrderState.PENDING_ENTRY
    
    simulator.run_next_event()
    assert simulator.current_time_ns == 2000
    assert order.state == OrderState.ACTIVE

def test_fill_mechanics(simulator):
    req = OrderRequest("O1", "test", "BTC", "BID", 50000.0, 1.0, 1000)
    order = simulator.submit_order(req, 1000)
    simulator.run_next_event() 
    
    assert order.state == OrderState.ACTIVE
    assert order.queue_ahead == 0.0 
    
    from apexflow.core.events import EventType
    mkt = MarketEvent(
        exchange="BINANCE",
        symbol="BTC",
        event_type=EventType.TRADE,
        exchange_timestamp_ns=3000,
        receive_timestamp_ns=3000,
        first_update_id=1,
        last_update_id=1,
        trade_price=50000.0, # Test passes float, but FillEngine expects floats in our simplified model anyway for this test.
        trade_quantity=0.5,
        trade_side=2, # SELL
        trade_id=1
    )
    simulator.push_market_event(mkt)
    simulator.run_next_event() 
    
    assert order.state == OrderState.PARTIALLY_FILLED
    assert order.filled_quantity == 0.5
    assert order.remaining_quantity == 0.5
    
    mkt2 = MarketEvent(
        exchange="BINANCE",
        symbol="BTC",
        event_type=EventType.TRADE,
        exchange_timestamp_ns=4000,
        receive_timestamp_ns=4000,
        first_update_id=2,
        last_update_id=2,
        trade_price=50000.0,
        trade_quantity=0.6,
        trade_side=2, # SELL
        trade_id=2
    )
    simulator.push_market_event(mkt2)
    simulator.run_next_event()
    
    assert order.state == OrderState.FILLED
    assert order.filled_quantity == 1.0
    assert order.remaining_quantity == 0.0
    
    assert simulator.portfolio.state.inventory == 1.0
    assert simulator.portfolio.state.cash == 100000.0 - 50000.0 

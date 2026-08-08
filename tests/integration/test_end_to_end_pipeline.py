import pytest
from apexflow.orderbook.book import OrderBook
from apexflow.market_making.models import MarketState
from apexflow.market_making.pricing import PricingUtility
from apexflow.market_making.inventory.controller import InventoryController
from apexflow.market_making.strategies.microprice import MicropriceStrategy
from apexflow.market_making.risk.gate import RiskGate
from apexflow.execution.engine import ExecutionSimulator
from apexflow.execution.latency.constant import ConstantLatencyModel
from apexflow.execution.fills.engine import FillEngine
from apexflow.execution.fees.model import FeeModel
from apexflow.execution.queue.risk_averse import RiskAverseQueue
from apexflow.execution.portfolio.accounting import PortfolioAccounting
from apexflow.execution.models import OrderRequest
from apexflow.hedging.models import HedgeRequirement, Urgency
from apexflow.hedging.venues.market_state import VenueMarketState, VenueHealth, VenueHealthStatus
from apexflow.hedging.costs.calculator import CostCalculator
from apexflow.hedging.optimizer.split import SplitVenueOptimizer

def test_full_trading_and_hedging_pipeline():
    # 1. Pricing & Inventory
    pricing = PricingUtility(tick_size=0.1, lot_size=0.01, min_order_size=0.01)
    inventory = InventoryController(target_inventory=0.0, max_inventory=10.0)
    
    # 2. Strategy Quoting
    config = {"base_spread_bps": 10.0, "base_order_size": 1.0, "microprice_coefficient": 0.5}
    strategy = MicropriceStrategy(config, pricing, inventory)
    
    state = MarketState(
        timestamp_ns=1000, mid_price=50000.0, microprice=50002.0,
        best_bid=49995.0, best_ask=50005.0, spread=10.0, spread_bps=2.0,
        fair_value=50000.0, inventory=0.0
    )
    strategy.update_market_state(state)
    quote = strategy.generate_quote()
    assert quote is not None
    
    # Risk Gate
    risk_gate = RiskGate(max_order_size=10.0, min_order_size=0.01, max_spread_bps=100.0, inventory_controller=inventory)
    valid, reason = risk_gate.evaluate(quote, state)
    assert valid
    
    # 3. Execution Simulator & Accounting
    portfolio = PortfolioAccounting(initial_capital=100000.0)
    fee_model = FeeModel(maker_fee=0.0001, taker_fee=0.0002)
    fill_engine = FillEngine(fee_model=fee_model, queue_model=RiskAverseQueue())
    latency_model = ConstantLatencyModel(entry_ns=50000)
    
    sim = ExecutionSimulator(latency_model=latency_model, fill_engine=fill_engine, portfolio=portfolio)
    
    order_req = OrderRequest(
        order_id="order-1",
        strategy_id="microprice",
        symbol="BTCUSDT",
        side="BID",
        price=quote.bid_price,
        quantity=quote.bid_size,
        timestamp_created=1000000
    )
    order = sim.submit_order(order_req, ts=1000000)
    assert order.state.name == "PENDING_ENTRY"
    
    # Run order arrival
    sim.run_next_event()
    assert order.state.name == "ACTIVE"
    
    # 4. Process Fill
    portfolio.process_fill("BID", quote.bid_price, quote.bid_size, fee=2.5)
    assert portfolio.state.inventory == quote.bid_size
    
    # 5. Multi-Venue Hedge Optimization
    state_a = VenueMarketState(
        venue="binance", instrument="BTCUSDT", timestamp_exchange_ns=1000, timestamp_local_ns=1000,
        best_bid=49999.0, best_ask=50001.0, bid_depth=10.0, ask_depth=10.0, maker_fee=0.0001, taker_fee=0.0002,
        expected_latency_ns=1_000_000, realized_volatility=0.01
    )
    state_b = VenueMarketState(
        venue="coinbase", instrument="BTCUSDT", timestamp_exchange_ns=1000, timestamp_local_ns=1000,
        best_bid=49998.0, best_ask=50000.5, bid_depth=10.0, ask_depth=10.0, maker_fee=0.00015, taker_fee=0.00025,
        expected_latency_ns=2_000_000, realized_volatility=0.01
    )
    
    states = {"binance": state_a, "coinbase": state_b}
    healths = {"binance": VenueHealth(status=VenueHealthStatus.HEALTHY, data_age_ns=0),
               "coinbase": VenueHealth(status=VenueHealthStatus.HEALTHY, data_age_ns=0)}
               
    calc = CostCalculator()
    hedge_optimizer = SplitVenueOptimizer(calc)
    
    req = HedgeRequirement(
        hedge_id="H1",
        timestamp_ns=1000,
        asset="BTC",
        exposure_before=quote.bid_size,
        target_exposure=0.0,
        urgency=Urgency.NORMAL
    )
    plan = hedge_optimizer.optimize(req, states, healths, reference_price=50000.0)
    
    assert plan is not None
    total_hedged = sum(a.quantity for a in plan.allocations)
    assert abs(total_hedged - quote.bid_size) < 1e-5
    
    # 6. Portfolio Reconciliation
    assert portfolio.reconcile(5000.5)

import heapq
from typing import List, Dict, Any
from dataclasses import dataclass, field
from apexflow.core.events import MarketEvent
from apexflow.execution.models import Order, OrderRequest, OrderState
from apexflow.execution.latency.base import LatencyModel
from apexflow.execution.fills.engine import FillEngine
from apexflow.execution.portfolio.accounting import PortfolioAccounting

class ExecEventType:
    MARKET_TICK = 1
    CANCEL_ARRIVE = 2
    ORDER_ARRIVE = 3

@dataclass(order=True)
class SimEvent:
    timestamp_ns: int
    event_type: int
    data: Any = field(compare=False)

class ExecutionSimulator:
    def __init__(self, 
                 latency_model: LatencyModel, 
                 fill_engine: FillEngine,
                 portfolio: PortfolioAccounting):
        self.latency_model = latency_model
        self.fill_engine = fill_engine
        self.portfolio = portfolio
        
        self.pq: List[SimEvent] = []
        self.active_orders: Dict[str, Order] = {}
        self.completed_orders: List[Order] = []
        
        self.current_time_ns = 0
        
        self.last_bid_depth: Dict[float, float] = {}
        self.last_ask_depth: Dict[float, float] = {}

    def push_market_event(self, event: MarketEvent):
        heapq.heappush(self.pq, SimEvent(event.exchange_timestamp_ns, ExecEventType.MARKET_TICK, event))

    def submit_order(self, request: OrderRequest, ts: int) -> Order:
        order = Order(request=request)
        
        order.transition_to(OrderState.PENDING_ENTRY, ts)
        order.entry_timestamp = ts
        
        arrival_ts = ts + self.latency_model.sample_entry_latency()
        heapq.heappush(self.pq, SimEvent(arrival_ts, ExecEventType.ORDER_ARRIVE, order))
        return order
        
    def cancel_order(self, order_id: str, ts: int):
        if order_id not in self.active_orders:
            # Might still be in flight
            return
            
        order = self.active_orders[order_id]
        if order.state not in (OrderState.ACTIVE, OrderState.PARTIALLY_FILLED):
            return
            
        order.transition_to(OrderState.PENDING_CANCEL, ts)
        arrival_ts = ts + self.latency_model.sample_entry_latency()
        heapq.heappush(self.pq, SimEvent(arrival_ts, ExecEventType.CANCEL_ARRIVE, order_id))

    def run_next_event(self) -> bool:
        if not self.pq:
            return False
            
        event = heapq.heappop(self.pq)
        self.current_time_ns = event.timestamp_ns
        
        if event.event_type == ExecEventType.MARKET_TICK:
            self._process_market_tick(event.data)
        elif event.event_type == ExecEventType.CANCEL_ARRIVE:
            self._process_cancel_arrive(event.data)
        elif event.event_type == ExecEventType.ORDER_ARRIVE:
            self._process_order_arrive(event.data)
            
        return True
        
    def _process_market_tick(self, mkt_event: MarketEvent):
        trade_price = mkt_event.trade_price
        trade_qty = mkt_event.trade_quantity
        
        depth_decrease = 0.0 # Simplified for now
        
        completed_ids = []
        for oid, order in self.active_orders.items():
            fill = self.fill_engine.process_passive_fills(
                order, trade_price, trade_qty, depth_decrease, self.current_time_ns
            )
            if fill:
                self.portfolio.process_fill(fill.side, fill.price, fill.quantity, fill.fee)
            
            if order.state in (OrderState.FILLED, OrderState.CANCELLED, OrderState.EXPIRED):
                completed_ids.append(oid)
                
        for oid in completed_ids:
            self.completed_orders.append(self.active_orders.pop(oid))
            
    def _process_order_arrive(self, order: Order):
        if order.state == OrderState.PENDING_CANCEL:
            order.transition_to(OrderState.CANCELLED, self.current_time_ns)
            self.completed_orders.append(order)
            return
            
        order.exchange_arrival_timestamp = self.current_time_ns
        
        # Setup Queue Position based on side
        if order.request.side.upper() == "BID":
            order.queue_ahead = self.last_bid_depth.get(order.request.price, 0.0)
        else:
            order.queue_ahead = self.last_ask_depth.get(order.request.price, 0.0)
        
        order.transition_to(OrderState.ACTIVE, self.current_time_ns)
        self.active_orders[order.request.order_id] = order
        
    def _process_cancel_arrive(self, order_id: str):
        if order_id in self.active_orders:
            order = self.active_orders[order_id]
            if order.state == OrderState.PENDING_CANCEL:
                order.transition_to(OrderState.CANCELLED, self.current_time_ns)
                self.completed_orders.append(self.active_orders.pop(order_id))

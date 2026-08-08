from typing import List, Optional
import uuid
from apexflow.execution.models import Order, OrderState, FillEvent
from apexflow.execution.fees.model import FeeModel
from apexflow.execution.queue.base import QueueModel

class FillEngine:
    def __init__(self, fee_model: FeeModel, queue_model: QueueModel):
        self.fee_model = fee_model
        self.queue_model = queue_model
        
    def process_passive_fills(self, 
                              order: Order, 
                              trade_price: float, 
                              trade_quantity: float, 
                              depth_decrease: float, 
                              ts: int) -> Optional[FillEvent]:
        if order.state not in (OrderState.ACTIVE, OrderState.PARTIALLY_FILLED):
            return None
            
        if trade_price != order.request.price:
            return None
            
        consumed = self.queue_model.evaluate_queue_advancement(
            price=trade_price,
            trade_quantity=trade_quantity,
            depth_decrease=depth_decrease,
            current_queue_ahead=order.queue_ahead
        )
        
        order.queue_ahead -= consumed
        if order.queue_ahead < 1e-9:
            order.queue_ahead = 0.0
            
        if order.queue_ahead == 0.0 and trade_quantity > consumed:
            fillable_quantity = trade_quantity - consumed
            actual_fill = min(fillable_quantity, order.remaining_quantity)
            
            if actual_fill > 1e-9:
                return self._execute_fill(order, actual_fill, trade_price, ts, is_maker=True)
                
        return None
        
    def _execute_fill(self, order: Order, fill_qty: float, price: float, ts: int, is_maker: bool) -> FillEvent:
        fee = self.fee_model.calculate_fee(price * fill_qty, is_maker)
        
        fill = FillEvent(
            fill_id=str(uuid.uuid4()),
            order_id=order.request.order_id,
            timestamp=ts,
            symbol=order.request.symbol,
            side=order.request.side,
            price=price,
            quantity=fill_qty,
            is_maker=is_maker,
            fee=fee
        )
        
        total_cost = (order.average_fill_price * order.filled_quantity) + (price * fill_qty)
        
        order.filled_quantity += fill_qty
        order.remaining_quantity -= fill_qty
        order.average_fill_price = total_cost / order.filled_quantity
        order.fees += fee
        
        if order.first_fill_timestamp is None:
            order.first_fill_timestamp = ts
        order.last_fill_timestamp = ts
        
        if order.remaining_quantity <= 1e-9:
            order.transition_to(OrderState.FILLED, ts)
        else:
            order.transition_to(OrderState.PARTIALLY_FILLED, ts)
            
        order.fills.append(fill)
        return fill

from enum import Enum
from dataclasses import dataclass, field
from typing import Optional, List

class OrderState(Enum):
    NEW = 1
    PENDING_ENTRY = 2
    ACTIVE = 3
    PARTIALLY_FILLED = 4
    FILLED = 5
    PENDING_CANCEL = 6
    CANCELLED = 7
    EXPIRED = 8
    REJECTED = 9

@dataclass(frozen=True)
class OrderRequest:
    order_id: str
    strategy_id: str
    symbol: str
    side: str
    price: float
    quantity: float
    timestamp_created: int

@dataclass(frozen=True)
class FillEvent:
    fill_id: str
    order_id: str
    timestamp: int
    symbol: str
    side: str
    price: float
    quantity: float
    is_maker: bool
    fee: float

@dataclass
class Order:
    request: OrderRequest
    state: OrderState = OrderState.NEW
    
    remaining_quantity: float = field(init=False)
    filled_quantity: float = 0.0
    average_fill_price: float = 0.0
    fees: float = 0.0
    
    queue_ahead: float = 0.0
    
    entry_timestamp: Optional[int] = None
    exchange_arrival_timestamp: Optional[int] = None
    first_fill_timestamp: Optional[int] = None
    last_fill_timestamp: Optional[int] = None
    completion_timestamp: Optional[int] = None
    
    rejection_reason: Optional[str] = None
    fills: List[FillEvent] = field(default_factory=list)
    
    def __post_init__(self):
        self.remaining_quantity = self.request.quantity

    def transition_to(self, new_state: OrderState, ts: int):
        if self.state in (OrderState.FILLED, OrderState.CANCELLED, OrderState.REJECTED, OrderState.EXPIRED):
            raise ValueError(f"Cannot transition from terminal state {self.state.name} to {new_state.name}")
            
        if self.state == OrderState.PENDING_CANCEL and new_state == OrderState.ACTIVE:
            raise ValueError("Cannot activate a pending cancel order")
            
        self.state = new_state
        if new_state in (OrderState.FILLED, OrderState.CANCELLED, OrderState.REJECTED, OrderState.EXPIRED):
            self.completion_timestamp = ts

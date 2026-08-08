from enum import Enum
from dataclasses import dataclass, field
from typing import List

class Side(Enum):
    BID = 1
    ASK = 2
    UNKNOWN = 3

class EventType(Enum):
    SNAPSHOT = 1
    DELTA = 2
    TRADE = 3

@dataclass
class PriceLevel:
    price: int      # Price in ticks
    quantity: int   # Quantity in lots

@dataclass
class MarketEvent:
    exchange: str
    symbol: str
    event_type: EventType
    exchange_timestamp_ns: int
    receive_timestamp_ns: int
    first_update_id: int
    last_update_id: int
    bids: List[PriceLevel] = field(default_factory=list)
    asks: List[PriceLevel] = field(default_factory=list)
    trade_price: int = 0
    trade_quantity: int = 0
    trade_side: int = 0 # 1 for BUY, 2 for SELL
    trade_id: int = 0

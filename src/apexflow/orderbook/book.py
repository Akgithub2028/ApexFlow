from typing import Dict, List, Optional, Tuple
from apexflow.core.events import MarketEvent, EventType

class OrderBookError(Exception):
    pass

class OrderBookStateError(OrderBookError):
    pass

class OrderBookSequenceError(OrderBookError):
    pass

class OrderBook:
    def __init__(self, symbol: str):
        self.symbol = symbol
        self.bids: Dict[int, int] = {}
        self.asks: Dict[int, int] = {}
        self.last_update_id: int = -1
        self.is_valid: bool = False
        
    def apply_snapshot(self, event: MarketEvent):
        if event.event_type != EventType.SNAPSHOT:
            raise ValueError("Expected a SNAPSHOT event")
            
        self.bids.clear()
        self.asks.clear()
        
        for level in event.bids:
            if level.price < 0:
                self.is_valid = False
                raise OrderBookStateError(f"Negative price on bid: {level.price}")
            if level.quantity > 0:
                self.bids[level.price] = level.quantity
                
        for level in event.asks:
            if level.price < 0:
                self.is_valid = False
                raise OrderBookStateError(f"Negative price on ask: {level.price}")
            if level.quantity > 0:
                self.asks[level.price] = level.quantity
                
        self.last_update_id = event.last_update_id
        self.is_valid = True
        self.validate()
        
    def apply_delta(self, event: MarketEvent):
        if not self.is_valid:
            raise OrderBookStateError("Order book is invalid, needs snapshot reconstruction.")
            
        if event.event_type != EventType.DELTA:
            raise ValueError("Expected a DELTA event")
            
        # Check sequence
        if event.first_update_id != self.last_update_id + 1:
            self.is_valid = False
            raise OrderBookSequenceError(f"Sequence gap detected: expected {self.last_update_id + 1}, got {event.first_update_id}")
            
        for level in event.bids:
            if level.price < 0:
                self.is_valid = False
                raise OrderBookStateError(f"Negative price on bid: {level.price}")
            if level.quantity < 0:
                self.is_valid = False
                raise OrderBookStateError(f"Negative quantity on bid: {level.quantity}")
            if level.quantity == 0:
                self.bids.pop(level.price, None)
            else:
                self.bids[level.price] = level.quantity
                
        for level in event.asks:
            if level.price < 0:
                self.is_valid = False
                raise OrderBookStateError(f"Negative price on ask: {level.price}")
            if level.quantity < 0:
                self.is_valid = False
                raise OrderBookStateError(f"Negative quantity on ask: {level.quantity}")
            if level.quantity == 0:
                self.asks.pop(level.price, None)
            else:
                self.asks[level.price] = level.quantity
                
        self.last_update_id = event.last_update_id
        self.validate()

    def best_bid(self) -> Optional[int]:
        if not self.bids:
            return None
        return max(self.bids.keys())

    def best_ask(self) -> Optional[int]:
        if not self.asks:
            return None
        return min(self.asks.keys())

    def mid_price(self) -> Optional[float]:
        bb = self.best_bid()
        ba = self.best_ask()
        if bb is None or ba is None:
            return None
        return (bb + ba) / 2.0

    def spread(self) -> Optional[int]:
        bb = self.best_bid()
        ba = self.best_ask()
        if bb is None or ba is None:
            return None
        return ba - bb

    def depth(self, levels: int) -> Tuple[List[Tuple[int, int]], List[Tuple[int, int]]]:
        sorted_bids = sorted(self.bids.items(), key=lambda x: x[0], reverse=True)[:levels]
        sorted_asks = sorted(self.asks.items(), key=lambda x: x[0])[:levels]
        return sorted_bids, sorted_asks

    def validate(self):
        bb = self.best_bid()
        ba = self.best_ask()
        if bb is not None and ba is not None:
            if bb >= ba:
                self.is_valid = False
                raise OrderBookStateError(f"Crossed book detected: bid {bb} >= ask {ba}")

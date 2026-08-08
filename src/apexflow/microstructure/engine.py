import math
from typing import Generator
from dataclasses import dataclass
from apexflow.core.events import MarketEvent, EventType
from apexflow.orderbook.book import OrderBook

@dataclass
class BaseFeatureRecord:
    timestamp_ns: int
    event_type: int
    mid_price: float
    microprice: float
    spread: float
    depth_bids_1: int
    depth_asks_1: int
    depth_bids_5: int
    depth_asks_5: int
    depth_bids_10: int
    depth_asks_10: int
    obi_1: float
    obi_5: float
    obi_10: float
    trade_price: int
    trade_quantity: int
    trade_side: int

class MicrostructureEngine:
    def __init__(self, symbol: str):
        self.ob = OrderBook(symbol)
        
    def _calculate_obi_and_depth(self, bids, asks, levels: int):
        bid_depth = sum(q for p, q in bids[:levels])
        ask_depth = sum(q for p, q in asks[:levels])
        if bid_depth + ask_depth == 0:
            return 0.0, bid_depth, ask_depth
        obi = (bid_depth - ask_depth) / (bid_depth + ask_depth)
        return obi, bid_depth, ask_depth

    def _calculate_microprice(self, bb_price, bb_qty, ba_price, ba_qty):
        total_qty = bb_qty + ba_qty
        if total_qty == 0:
            return 0.0
        return (ba_price * bb_qty + bb_price * ba_qty) / total_qty
        
    def process_event(self, event: MarketEvent) -> BaseFeatureRecord:
        if event.event_type == EventType.SNAPSHOT:
            self.ob.apply_snapshot(event)
        elif event.event_type == EventType.DELTA:
            self.ob.apply_delta(event)
        elif event.event_type == EventType.TRADE:
            pass # Trades do not update local L2 book in this architecture
            
        bids_10, asks_10 = self.ob.depth(10)
        
        obi_1, bd_1, ad_1 = self._calculate_obi_and_depth(bids_10, asks_10, 1)
        obi_5, bd_5, ad_5 = self._calculate_obi_and_depth(bids_10, asks_10, 5)
        obi_10, bd_10, ad_10 = self._calculate_obi_and_depth(bids_10, asks_10, 10)
        
        mid = self.ob.mid_price() or 0.0
        spread = self.ob.spread() or 0
        
        if bids_10 and asks_10:
            microprice = self._calculate_microprice(bids_10[0][0], bids_10[0][1], asks_10[0][0], asks_10[0][1])
        else:
            microprice = mid
            
        return BaseFeatureRecord(
            timestamp_ns=event.exchange_timestamp_ns,
            event_type=event.event_type.value,
            mid_price=mid,
            microprice=microprice,
            spread=spread,
            depth_bids_1=bd_1,
            depth_asks_1=ad_1,
            depth_bids_5=bd_5,
            depth_asks_5=ad_5,
            depth_bids_10=bd_10,
            depth_asks_10=ad_10,
            obi_1=obi_1,
            obi_5=obi_5,
            obi_10=obi_10,
            trade_price=event.trade_price,
            trade_quantity=event.trade_quantity,
            trade_side=event.trade_side
        )

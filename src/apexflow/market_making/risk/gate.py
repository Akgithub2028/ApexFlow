from typing import Tuple
from apexflow.market_making.models import Quote, MarketState
from apexflow.market_making.inventory.controller import InventoryController

class RiskGate:
    def __init__(self, 
                 max_order_size: float,
                 min_order_size: float,
                 max_spread_bps: float,
                 inventory_controller: InventoryController):
        self.max_order_size = max_order_size
        self.min_order_size = min_order_size
        self.max_spread_bps = max_spread_bps
        self.inventory_controller = inventory_controller

    def evaluate(self, quote: Quote, state: MarketState) -> Tuple[bool, str]:
        if quote.bid_price >= quote.ask_price:
            return False, "Crossed market"
        
        if quote.bid_price <= 0 or quote.ask_price <= 0:
            return False, "Negative or zero price"
            
        if quote.fair_value <= 0:
            return False, "Invalid fair value"
            
        spread_bps = (quote.ask_price - quote.bid_price) / quote.fair_value * 10000
        if spread_bps > self.max_spread_bps:
            return False, f"Spread {spread_bps:.2f} bps exceeds limit {self.max_spread_bps}"
            
        if quote.bid_size < 0 or quote.ask_size < 0:
            return False, "Negative quote size"
            
        if quote.bid_size > self.max_order_size or quote.ask_size > self.max_order_size:
            return False, "Size exceeds max limit"
            
        if quote.bid_size < self.min_order_size and quote.ask_size < self.min_order_size:
            return False, "Both sides below minimum order size"
            
        risk_state = self.inventory_controller.get_risk_state(state.inventory)
        
        if risk_state == "BREACH":
            ratio = self.inventory_controller.get_inventory_ratio(state.inventory)
            if ratio >= 0.999999 and quote.bid_size > 0:
                return False, "Inventory breach: cannot bid when max long"
            if ratio <= -0.999999 and quote.ask_size > 0:
                return False, "Inventory breach: cannot ask when max short"
                
        return True, ""

from typing import Optional
from apexflow.market_making.models import Quote, MarketState

class QuoteRefreshPolicy:
    def __init__(self, 
                 fv_movement_threshold_bps: float,
                 max_quote_age_ns: int):
        self.fv_movement_threshold_bps = fv_movement_threshold_bps
        self.max_quote_age_ns = max_quote_age_ns
        
    def should_refresh(self, current_quote: Optional[Quote], state: MarketState) -> bool:
        if current_quote is None:
            return True
            
        if current_quote.status not in ("ACTIVE", "NEW"):
            return True
            
        age_ns = state.timestamp_ns - current_quote.timestamp_ns
        if age_ns >= self.max_quote_age_ns:
            return True
            
        if state.inventory != current_quote.inventory:
            return True
            
        if current_quote.fair_value > 0:
            fv_move_bps = abs(state.fair_value - current_quote.fair_value) / current_quote.fair_value * 10000
            if fv_move_bps > self.fv_movement_threshold_bps:
                return True
                
        return False

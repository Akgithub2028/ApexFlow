from typing import Optional
from apexflow.market_making.base import MarketMakerStrategy
from apexflow.market_making.models import Quote, QuoteDiagnostics

class FixedSpreadStrategy(MarketMakerStrategy):
    def generate_quote(self) -> Optional[Quote]:
        if not self.state or self.state.fair_value <= 0:
            return None
            
        base_spread_bps = self.config.get("base_spread_bps", 5.0)
        base_order_size = self.config.get("base_order_size", 1.0)
        
        fv = self.state.fair_value
        half_spread = fv * (base_spread_bps / 10000.0) / 2.0
        
        bid_price_raw = fv - half_spread
        ask_price_raw = fv + half_spread
        
        bid = self.pricing.round_price(bid_price_raw, "BID")
        ask = self.pricing.round_price(ask_price_raw, "ASK")
        
        size = self.pricing.round_size(base_order_size)
        
        diag = QuoteDiagnostics(
            risk_state=self.inventory.get_risk_state(self.state.inventory)
        )
        
        return Quote(
            timestamp_ns=self.state.timestamp_ns,
            strategy_id="fixed_spread",
            fair_value=fv,
            reservation_price=fv,
            bid_price=bid,
            ask_price=ask,
            bid_size=size,
            ask_size=size,
            spread=ask - bid,
            spread_bps=(ask - bid) / fv * 10000 if fv > 0 else 0,
            inventory=self.state.inventory,
            diagnostics=diag
        )

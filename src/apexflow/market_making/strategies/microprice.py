from typing import Optional
from apexflow.market_making.base import MarketMakerStrategy
from apexflow.market_making.models import Quote, QuoteDiagnostics

class MicropriceStrategy(MarketMakerStrategy):
    def generate_quote(self) -> Optional[Quote]:
        if not self.state or self.state.fair_value <= 0:
            return None
            
        base_spread_bps = self.config.get("base_spread_bps", 5.0)
        k_micro = self.config.get("microprice_coefficient", 0.5)
        base_order_size = self.config.get("base_order_size", 1.0)
        
        fv = self.state.fair_value
        microprice = self.state.microprice
        
        micro_edge = 0.0
        if microprice > 0:
            micro_edge = microprice - fv
            
        reservation_price = fv + (k_micro * micro_edge)
        rp_shift = reservation_price - fv
        
        half_spread = fv * (base_spread_bps / 10000.0) / 2.0
        
        bid = self.pricing.round_price(reservation_price - half_spread, "BID")
        ask = self.pricing.round_price(reservation_price + half_spread, "ASK")
        size = self.pricing.round_size(base_order_size)
        
        diag = QuoteDiagnostics(
            reservation_price_shift=rp_shift,
            microprice_edge=micro_edge,
            risk_state=self.inventory.get_risk_state(self.state.inventory)
        )
        
        return Quote(
            timestamp_ns=self.state.timestamp_ns,
            strategy_id="microprice",
            fair_value=fv,
            reservation_price=reservation_price,
            bid_price=bid,
            ask_price=ask,
            bid_size=size,
            ask_size=size,
            spread=ask - bid,
            spread_bps=(ask - bid) / fv * 10000 if fv > 0 else 0,
            inventory=self.state.inventory,
            diagnostics=diag
        )

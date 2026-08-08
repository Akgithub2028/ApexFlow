from typing import Optional
from apexflow.market_making.base import MarketMakerStrategy
from apexflow.market_making.models import Quote, QuoteDiagnostics

class InventorySkewStrategy(MarketMakerStrategy):
    def generate_quote(self) -> Optional[Quote]:
        if not self.state or self.state.fair_value <= 0:
            return None
            
        base_spread_bps = self.config.get("base_spread_bps", 5.0)
        gamma = self.config.get("gamma", 0.001) # e.g. 0.001 = 10 bps max shift
        base_order_size = self.config.get("base_order_size", 1.0)
        
        fv = self.state.fair_value
        inv_ratio = self.inventory.get_inventory_ratio(self.state.inventory)
        
        rp_shift_ratio = -gamma * inv_ratio
        reservation_price = fv * (1 + rp_shift_ratio)
        rp_shift = reservation_price - fv
        
        half_spread = fv * (base_spread_bps / 10000.0) / 2.0
        
        bid = self.pricing.round_price(reservation_price - half_spread, "BID")
        ask = self.pricing.round_price(reservation_price + half_spread, "ASK")
        
        bid_size = base_order_size * max(0.0, 1.0 - inv_ratio)
        ask_size = base_order_size * max(0.0, 1.0 + inv_ratio)
        
        bid_size = self.pricing.round_size(bid_size)
        ask_size = self.pricing.round_size(ask_size)
        
        diag = QuoteDiagnostics(
            reservation_price_shift=rp_shift,
            inventory_ratio=inv_ratio,
            risk_state=self.inventory.get_risk_state(self.state.inventory)
        )
        
        return Quote(
            timestamp_ns=self.state.timestamp_ns,
            strategy_id="inventory_skew",
            fair_value=fv,
            reservation_price=reservation_price,
            bid_price=bid,
            ask_price=ask,
            bid_size=bid_size,
            ask_size=ask_size,
            spread=ask - bid,
            spread_bps=(ask - bid) / fv * 10000 if fv > 0 else 0,
            inventory=self.state.inventory,
            diagnostics=diag
        )

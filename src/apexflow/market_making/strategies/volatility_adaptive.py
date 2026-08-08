from typing import Optional
import math
from apexflow.market_making.base import MarketMakerStrategy
from apexflow.market_making.models import Quote, QuoteDiagnostics

class VolatilityAdaptiveStrategy(MarketMakerStrategy):
    def generate_quote(self) -> Optional[Quote]:
        if not self.state or self.state.fair_value <= 0:
            return None
            
        base_spread_bps = self.config.get("base_spread_bps", 5.0)
        vol_coeff = self.config.get("volatility_coefficient", 100.0)
        min_spread_bps = self.config.get("min_spread_bps", 1.0)
        max_spread_bps = self.config.get("max_spread_bps", 50.0)
        base_order_size = self.config.get("base_order_size", 1.0)
        
        fv = self.state.fair_value
        
        vol = self.state.realized_volatility
        if vol < 0 or math.isnan(vol):
            vol = 0.0
            
        vol_comp = vol_coeff * vol 
        
        spread_bps = base_spread_bps + vol_comp
        spread_bps = max(min_spread_bps, min(spread_bps, max_spread_bps))
        
        half_spread = fv * (spread_bps / 10000.0) / 2.0
        
        bid = self.pricing.round_price(fv - half_spread, "BID")
        ask = self.pricing.round_price(fv + half_spread, "ASK")
        size = self.pricing.round_size(base_order_size)
        
        diag = QuoteDiagnostics(
            volatility_component=vol_comp,
            risk_state=self.inventory.get_risk_state(self.state.inventory)
        )
        
        return Quote(
            timestamp_ns=self.state.timestamp_ns,
            strategy_id="volatility_adaptive",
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

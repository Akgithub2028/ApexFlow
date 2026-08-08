from typing import Optional
import math
from apexflow.market_making.base import MarketMakerStrategy
from apexflow.market_making.models import Quote, QuoteDiagnostics

class AdaptiveMarketMaker(MarketMakerStrategy):
    def generate_quote(self) -> Optional[Quote]:
        if not self.state or self.state.fair_value <= 0:
            return None
            
        base_spread_bps = self.config.get("base_spread_bps", 5.0)
        min_spread_bps = self.config.get("min_spread_bps", 1.0)
        max_spread_bps = self.config.get("max_spread_bps", 50.0)
        base_order_size = self.config.get("base_order_size", 1.0)
        
        gamma = self.config.get("gamma", 0.001)
        k_micro = self.config.get("microprice_coefficient", 0.5)
        vol_coeff = self.config.get("volatility_coefficient", 100.0)
        obi_coeff = self.config.get("obi_coefficient", 0.0005)
        liq_coeff = self.config.get("liquidity_coefficient", 1.0)
        
        fv = self.state.fair_value
        inv_ratio = self.inventory.get_inventory_ratio(self.state.inventory)
        
        rp_shift_inv = -gamma * inv_ratio
        
        micro_edge = self.state.microprice - fv if self.state.microprice > 0 else 0.0
        rp_shift_micro = k_micro * micro_edge / fv if fv > 0 else 0.0
        
        obi = self.state.obi_5
        if math.isnan(obi):
            obi = 0.0
        rp_shift_obi = obi_coeff * obi
        
        total_rp_shift_ratio = rp_shift_inv + rp_shift_micro + rp_shift_obi
        reservation_price = fv * (1 + total_rp_shift_ratio)
        rp_shift = reservation_price - fv
        
        vol = self.state.realized_volatility
        if vol < 0 or math.isnan(vol):
            vol = 0.0
        vol_comp = vol_coeff * vol
        
        depth_penalty = 0.0
        total_depth = self.state.bid_depth + self.state.ask_depth
        if total_depth > 0:
            ref_depth = self.config.get("reference_depth", 10.0)
            depth_ratio = ref_depth / total_depth
            depth_penalty = liq_coeff * min(10.0, depth_ratio)
            
        spread_bps = base_spread_bps + vol_comp + depth_penalty
        spread_bps = max(min_spread_bps, min(spread_bps, max_spread_bps))
        half_spread = fv * (spread_bps / 10000.0) / 2.0
        
        bid_size = base_order_size * max(0.0, 1.0 - inv_ratio)
        ask_size = base_order_size * max(0.0, 1.0 + inv_ratio)
        
        bid = self.pricing.round_price(reservation_price - half_spread, "BID")
        ask = self.pricing.round_price(reservation_price + half_spread, "ASK")
        bid_size = self.pricing.round_size(bid_size)
        ask_size = self.pricing.round_size(ask_size)
        
        diag = QuoteDiagnostics(
            reservation_price_shift=rp_shift,
            volatility_component=vol_comp,
            imbalance_component=rp_shift_obi,
            liquidity_component=depth_penalty,
            inventory_ratio=inv_ratio,
            microprice_edge=micro_edge,
            risk_state=self.inventory.get_risk_state(self.state.inventory)
        )
        
        return Quote(
            timestamp_ns=self.state.timestamp_ns,
            strategy_id="adaptive",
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

import math
from dataclasses import dataclass
from typing import Optional
from apexflow.hedging.venues.market_state import VenueMarketState
from apexflow.hedging.models import Urgency

@dataclass
class CostBreakdown:
    price_cost: float
    spread_cost: float
    fee_cost: float
    slippage_cost: float
    latency_penalty: float
    venue_risk_penalty: float
    total_cost: float
    execution_price: float

class CostCalculator:
    def __init__(self, latency_weight: float = 1.0, risk_weight: float = 1.0):
        self.latency_weight = latency_weight
        self.risk_weight = risk_weight

    def calculate_expected_cost(self, 
                                state: VenueMarketState, 
                                quantity: float, 
                                side: str, 
                                urgency: Urgency,
                                reference_price: float) -> Optional[CostBreakdown]:
        if quantity <= 0:
            return None
            
        target_price = state.best_ask if side == "BUY" else state.best_bid
        depth_available = state.ask_depth if side == "BUY" else state.bid_depth
        
        if depth_available <= 1e-9:
            return None
            
        qty_ratio = quantity / depth_available
        if qty_ratio > 1.0:
            return None
            
        max_slippage = state.spread * qty_ratio
        avg_slippage = max_slippage / 2.0
        
        if side == "BUY":
            execution_price = target_price + avg_slippage
            price_cost = execution_price - reference_price
        else:
            execution_price = target_price - avg_slippage
            price_cost = reference_price - execution_price
            
        slippage_cost = avg_slippage
        
        notional = execution_price * quantity
        fee_cost = (notional * state.taker_fee) / quantity
        
        latency_penalty = state.realized_volatility * state.expected_latency_ns / 1e9 * self.latency_weight
        
        risk_penalty = qty_ratio * self.risk_weight
        if urgency == Urgency.CRITICAL:
            risk_penalty *= 2.0
            
        total = price_cost + fee_cost + latency_penalty + risk_penalty
        
        return CostBreakdown(
            price_cost=price_cost,
            spread_cost=state.spread,
            fee_cost=fee_cost,
            slippage_cost=slippage_cost,
            latency_penalty=latency_penalty,
            venue_risk_penalty=risk_penalty,
            total_cost=total,
            execution_price=execution_price
        )

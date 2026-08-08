from dataclasses import dataclass, field
from typing import Optional

@dataclass(frozen=True)
class MarketState:
    timestamp_ns: int
    
    mid_price: float
    microprice: float
    best_bid: float
    best_ask: float
    spread: float
    spread_bps: float
    
    fair_value: float
    
    etp_nav: Optional[float] = None
    etp_inav: Optional[float] = None
    premium_discount: Optional[float] = None
    
    realized_volatility: float = 0.0
    
    obi_1: float = 0.0
    obi_5: float = 0.0
    obi_10: float = 0.0
    
    bid_depth: float = 0.0
    ask_depth: float = 0.0
    
    trade_intensity: float = 0.0
    signed_volume: float = 0.0
    order_flow_imbalance: float = 0.0
    
    inventory: float = 0.0
    cash: float = 0.0
    target_inventory: float = 0.0
    
@dataclass(frozen=True)
class QuoteDiagnostics:
    reservation_price_shift: float = 0.0
    volatility_component: float = 0.0
    imbalance_component: float = 0.0
    liquidity_component: float = 0.0
    inventory_ratio: float = 0.0
    microprice_edge: float = 0.0
    risk_state: str = "GREEN"

@dataclass(frozen=True)
class Quote:
    timestamp_ns: int
    strategy_id: str
    
    fair_value: float
    reservation_price: float
    
    bid_price: float
    ask_price: float
    bid_size: float
    ask_size: float
    
    spread: float
    spread_bps: float
    
    inventory: float
    
    diagnostics: QuoteDiagnostics
    status: str = "NEW" 
    rejection_reason: Optional[str] = None

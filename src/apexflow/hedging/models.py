from enum import Enum
from dataclasses import dataclass
from typing import List, Dict

class Urgency(Enum):
    LOW = 1
    NORMAL = 2
    HIGH = 3
    CRITICAL = 4

@dataclass
class HedgeRequirement:
    hedge_id: str
    timestamp_ns: int
    asset: str
    exposure_before: float
    target_exposure: float
    urgency: Urgency
    
    @property
    def required_quantity(self) -> float:
        return abs(self.exposure_before - self.target_exposure)
        
    @property
    def side(self) -> str:
        """
        Sign convention: 
        If exposure > target, we are too long, we need to SELL.
        If exposure < target, we are too short, we need to BUY.
        """
        return "SELL" if self.exposure_before > self.target_exposure else "BUY"

@dataclass
class HedgeAllocation:
    venue: str
    instrument: str
    quantity: float

@dataclass
class HedgePlan:
    hedge_id: str
    timestamp_ns: int
    asset: str
    allocations: List[HedgeAllocation]
    side: str
    expected_execution_price: float
    expected_cost: float
    expected_fees: float
    expected_slippage: float
    expected_latency_penalty: float
    score: float
    reason: str

from dataclasses import dataclass
from enum import Enum

class VenueHealthStatus(Enum):
    HEALTHY = 1
    STALE = 2
    DOWN = 3

@dataclass
class VenueMarketState:
    venue: str
    instrument: str
    timestamp_exchange_ns: int
    timestamp_local_ns: int
    best_bid: float
    best_ask: float
    bid_depth: float
    ask_depth: float
    maker_fee: float
    taker_fee: float
    expected_latency_ns: int
    realized_volatility: float
    funding_rate: float = 0.0
    
    @property
    def mid(self) -> float:
        return (self.best_bid + self.best_ask) / 2.0
        
    @property
    def spread(self) -> float:
        return self.best_ask - self.best_bid
        
    @property
    def spread_bps(self) -> float:
        return self.spread / self.mid * 10000.0 if self.mid > 0 else 0.0

@dataclass
class VenueHealth:
    status: VenueHealthStatus
    data_age_ns: int
    max_staleness_ns: int = 5_000_000_000 # 5 seconds
    
    @property
    def is_executable(self) -> bool:
        return self.status == VenueHealthStatus.HEALTHY and self.data_age_ns <= self.max_staleness_ns

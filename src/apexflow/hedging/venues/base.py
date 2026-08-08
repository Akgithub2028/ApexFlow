from abc import ABC, abstractmethod
from typing import Optional
from apexflow.hedging.venues.market_state import VenueMarketState, VenueHealth

class VenueAdapter(ABC):
    @abstractmethod
    def get_market_state(self, current_time_ns: int) -> Optional[VenueMarketState]:
        pass
        
    @abstractmethod
    def get_health(self, current_time_ns: int) -> VenueHealth:
        pass

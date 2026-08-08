from abc import ABC, abstractmethod
from typing import Optional, Dict, Any
from apexflow.market_making.models import MarketState, Quote
from apexflow.market_making.pricing import PricingUtility
from apexflow.market_making.inventory.controller import InventoryController

class MarketMakerStrategy(ABC):
    def __init__(self, 
                 config: Dict[str, Any],
                 pricing: PricingUtility,
                 inventory_controller: InventoryController):
        self.config = config
        self.pricing = pricing
        self.inventory = inventory_controller
        self.state: Optional[MarketState] = None

    def update_market_state(self, state: MarketState):
        self.state = state

    @abstractmethod
    def generate_quote(self) -> Optional[Quote]:
        """
        Generates a quote based on current state.
        Returns None if quoting is suspended.
        """
        pass

import math

class PricingUtility:
    def __init__(self, tick_size: float, lot_size: float, min_order_size: float):
        self.tick_size = tick_size
        self.lot_size = lot_size
        self.min_order_size = min_order_size
        
    def round_price(self, price: float, side: str) -> float:
        """
        Rounds price safely.
        Bids should be rounded DOWN.
        Asks should be rounded UP.
        """
        # Add small epsilon to avoid float arithmetic floor/ceil errors
        eps = 1e-9
        if side.upper() == "BID":
            val = math.floor((price + eps) / self.tick_size) * self.tick_size
        elif side.upper() == "ASK":
            val = math.ceil((price - eps) / self.tick_size) * self.tick_size
        else:
            val = round(price / self.tick_size) * self.tick_size
            
        return round(val, 8)

    def round_size(self, size: float) -> float:
        """
        Sizes should generally be rounded DOWN to avoid breaching risk limits.
        """
        eps = 1e-9
        rounded = math.floor((size + eps) / self.lot_size) * self.lot_size
        if rounded < self.min_order_size:
            return 0.0
        return round(rounded, 8)

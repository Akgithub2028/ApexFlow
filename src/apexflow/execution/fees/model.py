from dataclasses import dataclass

@dataclass(frozen=True)
class FeeModel:
    maker_fee: float # e.g. -0.0001 for -1 bps rebate
    taker_fee: float # e.g. 0.0005 for 5 bps
    
    def calculate_fee(self, notional_value: float, is_maker: bool) -> float:
        rate = self.maker_fee if is_maker else self.taker_fee
        return notional_value * rate

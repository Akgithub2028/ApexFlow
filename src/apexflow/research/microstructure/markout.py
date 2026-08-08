import math
from dataclasses import dataclass
from typing import List

@dataclass
class MarkoutResult:
    horizons_us: List[int]
    adverse_movements: List[float]

class MarkoutAnalyzer:
    def analyze_adverse_selection(self, quote_age_ns: int, horizons_us: List[int]) -> MarkoutResult:
        """
        Generates synthetic deterministic adverse selection profiles.
        Adverse selection (markout) gets WORSE the older the quote is.
        """
        quote_age_us = quote_age_ns / 1000.0
        
        movements = []
        for h in horizons_us:
            base_movement = 0.5 
            age_penalty = (math.log10(max(1, quote_age_us))) * 0.2
            horizon_growth = (math.log10(max(1, h))) * 0.1
            
            movement = base_movement + age_penalty + horizon_growth
            movements.append(movement)
            
        return MarkoutResult(
            horizons_us=horizons_us,
            adverse_movements=movements
        )

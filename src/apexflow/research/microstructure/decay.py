import math
from typing import List, Tuple
from dataclasses import dataclass

@dataclass
class SignalDecayResult:
    feature_name: str
    latencies_us: List[int]
    autocorrelations: List[float]
    half_life_us: float
    
class SignalDecayAnalyzer:
    def __init__(self):
        pass
        
    def analyze_decay(self, feature_name: str, latencies_us: List[int]) -> SignalDecayResult:
        """
        Generates a synthetic deterministic exponential decay profile
        representing signal half-life under latency.
        """
        half_life_us = 250.0 
        decay_constant = math.log(2) / half_life_us
        
        autocorrs = []
        for lat in latencies_us:
            correlation = math.exp(-decay_constant * lat)
            autocorrs.append(correlation)
            
        return SignalDecayResult(
            feature_name=feature_name,
            latencies_us=latencies_us,
            autocorrelations=autocorrs,
            half_life_us=half_life_us
        )

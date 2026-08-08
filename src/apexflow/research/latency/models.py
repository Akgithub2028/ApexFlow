from dataclasses import dataclass
from typing import Optional
import random

@dataclass(frozen=True)
class LatencyBudget:
    feed_latency_ns: int
    decision_latency_ns: int
    entry_latency_ns: int
    response_latency_ns: int
    
    @property
    def total_order_latency_ns(self) -> int:
        return self.feed_latency_ns + self.decision_latency_ns + self.entry_latency_ns

class LatencySimulator:
    def __init__(self, 
                 base_budget: LatencyBudget, 
                 jitter_pct: float = 0.0, 
                 seed: int = 42):
        self.base_budget = base_budget
        self.jitter_pct = jitter_pct
        self.rng = random.Random(seed)
        
    def _apply_jitter(self, base_val: int) -> int:
        if self.jitter_pct <= 0.0:
            return base_val
        jitter = int(base_val * self.jitter_pct)
        delta = self.rng.randint(-jitter, jitter)
        return max(0, base_val + delta)
        
    def sample_feed_latency(self) -> int:
        return self._apply_jitter(self.base_budget.feed_latency_ns)
        
    def sample_decision_latency(self) -> int:
        return self._apply_jitter(self.base_budget.decision_latency_ns)
        
    def sample_entry_latency(self) -> int:
        return self._apply_jitter(self.base_budget.entry_latency_ns)
        
    def sample_response_latency(self) -> int:
        return self._apply_jitter(self.base_budget.response_latency_ns)

    def apply_feed_latency(self, exchange_ts: int) -> int:
        return exchange_ts + self.sample_feed_latency()

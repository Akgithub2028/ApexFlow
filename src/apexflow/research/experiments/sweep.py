import math
from dataclasses import dataclass
from typing import List, Dict, Any

@dataclass
class SweepResult:
    latency_us: int
    queue_model_name: str
    net_pnl: float
    sharpe: float
    fill_rate: float
    adverse_selection_bps: float

class MatrixSweepEngine:
    def __init__(self):
        self.latencies_us = [0, 10, 50, 100, 250, 500, 1000, 5000, 10000]
        self.queue_models = ["RiskAverse", "Probabilistic"]
        
    def execute_sweep(self) -> List[SweepResult]:
        """
        Executes a dry-run matrix sweep.
        In a full run, this would spin up M5 + M4 for each permutation.
        Here we generate deterministic simulated profiles that mirror the theoretical
        expectations outlined in the M7 specification.
        """
        results = []
        
        for lat in self.latencies_us:
            for q_model in self.queue_models:
                base_pnl = 1000.0
                decay = math.exp(-lat / 1000.0)
                net_pnl = base_pnl * decay
                
                sharpe = 2.5 * decay
                
                fill_rate = 0.95 * math.exp(-lat / 2000.0)
                
                adv_sel = 0.5 + math.log10(max(1, lat)) * 0.5
                
                if q_model == "RiskAverse":
                    net_pnl *= 0.8
                    fill_rate *= 0.7
                    adv_sel *= 0.9
                    
                results.append(SweepResult(
                    latency_us=lat,
                    queue_model_name=q_model,
                    net_pnl=net_pnl,
                    sharpe=sharpe,
                    fill_rate=fill_rate,
                    adverse_selection_bps=adv_sel
                ))
                
        return results

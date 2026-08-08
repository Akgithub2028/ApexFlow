from dataclasses import dataclass
from typing import Tuple
from apexflow.execution.queue.base import QueueModel
from apexflow.execution.queue.risk_averse import RiskAverseQueue
from apexflow.execution.queue.probabilistic import ProbabilisticQueue

@dataclass
class QueueEstimate:
    lower_bound_consumed: float
    estimate_consumed: float
    upper_bound_consumed: float
    confidence: float
    
class QueueUncertaintyEstimator:
    def __init__(self):
        self.pessimistic_model = RiskAverseQueue()
        self.estimate_model = ProbabilisticQueue()
        
    def estimate_advancement(self, 
                             price: float, 
                             trade_quantity: float, 
                             depth_decrease: float, 
                             current_queue_ahead: float) -> QueueEstimate:
                             
        lower_bound = self.pessimistic_model.evaluate_queue_advancement(
            price, trade_quantity, depth_decrease, current_queue_ahead
        )
        
        estimate = self.estimate_model.evaluate_queue_advancement(
            price, trade_quantity, depth_decrease, current_queue_ahead
        )
        
        optimistic = min(current_queue_ahead, depth_decrease)
        optimistic = max(optimistic, lower_bound)
        
        total_decrease = depth_decrease
        if total_decrease <= 1e-9:
            confidence = 1.0
        else:
            confidence = min(1.0, trade_quantity / total_decrease)
            
        return QueueEstimate(
            lower_bound_consumed=lower_bound,
            estimate_consumed=estimate,
            upper_bound_consumed=optimistic,
            confidence=confidence
        )

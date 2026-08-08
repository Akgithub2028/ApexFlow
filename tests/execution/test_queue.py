import pytest
from apexflow.execution.queue.risk_averse import RiskAverseQueue
from apexflow.execution.queue.probabilistic import ProbabilisticQueue

def test_risk_averse_queue():
    queue = RiskAverseQueue()
    
    consumed = queue.evaluate_queue_advancement(50000.0, 1.0, 1.0, 2.0)
    assert consumed == 1.0
    
    consumed_cancel = queue.evaluate_queue_advancement(50000.0, 0.0, 1.0, 2.0)
    assert consumed_cancel == 0.0

def test_probabilistic_queue():
    queue = ProbabilisticQueue()
    
    consumed = queue.evaluate_queue_advancement(50000.0, 1.0, 1.0, 2.0)
    assert consumed == 1.0
    
    consumed_cancel = queue.evaluate_queue_advancement(50000.0, 0.0, 1.0, 2.0)
    assert consumed_cancel == 0.5
    
    consumed_mixed = queue.evaluate_queue_advancement(50000.0, 1.0, 3.0, 2.0)
    assert consumed_mixed == 2.0

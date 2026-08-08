import pytest
from apexflow.research.queue.uncertainty import QueueUncertaintyEstimator

def test_queue_bounds():
    est = QueueUncertaintyEstimator()
    
    result = est.estimate_advancement(50000.0, 1.0, 2.0, 5.0)
    
    assert result.lower_bound_consumed == 1.0
    assert result.estimate_consumed == 1.5
    assert result.upper_bound_consumed == 2.0
    
    assert result.lower_bound_consumed <= result.estimate_consumed <= result.upper_bound_consumed
    
    assert result.confidence == 0.5 

from apexflow.execution.queue.base import QueueModel

class ProbabilisticQueue(QueueModel):
    def evaluate_queue_advancement(self, 
                                   price: float, 
                                   trade_quantity: float, 
                                   depth_decrease: float, 
                                   current_queue_ahead: float) -> float:
        """
        Trades consume deterministically from the front.
        Non-trade cancellations consume probabilistically from front and back uniformly.
        """
        consumed = 0.0
        remaining_ahead = current_queue_ahead
        
        if trade_quantity > 0:
            trade_consumed = min(remaining_ahead, trade_quantity)
            consumed += trade_consumed
            remaining_ahead -= trade_consumed
            
        cancellations = depth_decrease - trade_quantity
        if cancellations > 0 and remaining_ahead > 0:
            cancel_consumed = min(remaining_ahead, cancellations * 0.5)
            consumed += cancel_consumed
            
        return consumed

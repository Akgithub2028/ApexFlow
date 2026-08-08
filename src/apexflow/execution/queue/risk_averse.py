from apexflow.execution.queue.base import QueueModel

class RiskAverseQueue(QueueModel):
    def evaluate_queue_advancement(self, 
                                   price: float, 
                                   trade_quantity: float, 
                                   depth_decrease: float, 
                                   current_queue_ahead: float) -> float:
        """
        Risk-averse model only advances queue via explicit trades at this price.
        Non-trade cancellations are assumed to happen behind us.
        """
        if trade_quantity <= 0:
            return 0.0
            
        consumed = min(current_queue_ahead, trade_quantity)
        return consumed

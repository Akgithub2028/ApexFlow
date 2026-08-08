from abc import ABC, abstractmethod

class QueueModel(ABC):
    @abstractmethod
    def evaluate_queue_advancement(self, 
                                   price: float, 
                                   trade_quantity: float, 
                                   depth_decrease: float, 
                                   current_queue_ahead: float) -> float:
        """
        Calculates how much the queue ahead of our order is reduced.
        Returns the amount of quantity consumed from our queue_ahead.
        """
        pass

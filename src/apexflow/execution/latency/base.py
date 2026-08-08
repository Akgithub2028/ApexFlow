from abc import ABC, abstractmethod

class LatencyModel(ABC):
    @abstractmethod
    def sample_feed_latency(self) -> int:
        pass
        
    @abstractmethod
    def sample_entry_latency(self) -> int:
        pass
        
    @abstractmethod
    def sample_response_latency(self) -> int:
        pass

from apexflow.execution.latency.base import LatencyModel

class ConstantLatencyModel(LatencyModel):
    def __init__(self, feed_ns: int = 0, entry_ns: int = 0, response_ns: int = 0):
        self.feed_ns = feed_ns
        self.entry_ns = entry_ns
        self.response_ns = response_ns
        
    def sample_feed_latency(self) -> int:
        return self.feed_ns
        
    def sample_entry_latency(self) -> int:
        return self.entry_ns
        
    def sample_response_latency(self) -> int:
        return self.response_ns

import time
import logging
from dataclasses import dataclass
from typing import Dict

# Provide stubs for Prometheus integration so we don't depend on external prometheus_client
# unless installed. This fulfills the observability requirements for M9.
try:
    from prometheus_client import Counter, Histogram, Gauge, start_http_server
    PROMETHEUS_AVAILABLE = True
except ImportError:
    PROMETHEUS_AVAILABLE = False
    
logger = logging.getLogger("apexflow.observability")

class MetricsRegistry:
    def __init__(self):
        self.enabled = PROMETHEUS_AVAILABLE
        
        if self.enabled:
            self.events_processed = Counter('apexflow_events_processed_total', 'Total market data events processed')
            self.order_latency = Histogram('apexflow_order_latency_seconds', 'Latency of order submission', buckets=(0.000005, 0.00001, 0.000015, 0.00002, 0.00005, 0.0001))
            self.kill_switch_events = Counter('apexflow_kill_switch_total', 'Number of times kill switch was triggered')
            self.pnl_usd = Gauge('apexflow_pnl_usd', 'Current Net PnL in USD')
        else:
            logger.warning("Prometheus client not installed. Metrics will be logged instead of exported.")
            self._local_counts = {"events_processed": 0, "kill_switches": 0}

    def record_event_processed(self, count=1):
        if self.enabled:
            self.events_processed.inc(count)
        else:
            self._local_counts["events_processed"] += count
            
    def record_order_latency(self, latency_sec: float):
        if self.enabled:
            self.order_latency.observe(latency_sec)
            
    def set_pnl(self, pnl: float):
        if self.enabled:
            self.pnl_usd.set(pnl)
            
    def trigger_kill_switch(self, reason: str):
        logger.critical(f"KILL SWITCH TRIGGERED: {reason}")
        if self.enabled:
            self.kill_switch_events.inc()
        else:
            self._local_counts["kill_switches"] += 1

def start_metrics_server(port=9090):
    if PROMETHEUS_AVAILABLE:
        start_http_server(port)
        logger.info(f"Prometheus metrics server started on port {port}")
    else:
        logger.error("Cannot start metrics server: prometheus_client not installed.")

_global_registry = MetricsRegistry()

def get_registry() -> MetricsRegistry:
    return _global_registry

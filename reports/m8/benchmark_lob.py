import time
import random
import statistics
import sys
try:
    import apexflow_cpp
except ImportError as e:
    print(f"Failed to import apexflow_cpp: {e}")
    sys.exit(1)

class PythonL2OrderBook:
    def __init__(self):
        self.bids = {}
        self.asks = {}
        
    def apply_update(self, price_ticks, qty_lots, is_bid):
        if is_bid:
            if qty_lots <= 0:
                self.bids.pop(price_ticks, None)
            else:
                self.bids[price_ticks] = qty_lots
        else:
            if qty_lots <= 0:
                self.asks.pop(price_ticks, None)
            else:
                self.asks[price_ticks] = qty_lots
                
    def apply_batch(self, updates):
        for u in updates:
            self.apply_update(u[0], u[1], u[2])

def generate_updates(count=1_000_000):
    updates = []
    # Base price around 50000
    for _ in range(count):
        price = random.randint(49000, 51000)
        qty = random.randint(0, 10) # 0 means delete
        is_bid = random.choice([True, False])
        updates.append((price, qty, is_bid))
    return updates

def run_benchmark():
    print("Generating 1M synthetic updates...")
    raw_updates = generate_updates(1_000_000)
    
    # Convert to C++ updates
    cpp_updates = [apexflow_cpp.Update(p, q, b) for p, q, b in raw_updates]
    
    print("Running Python Baseline...")
    py_book = PythonL2OrderBook()
    start_time = time.perf_counter()
    py_book.apply_batch(raw_updates)
    py_duration = time.perf_counter() - start_time
    
    print(f"Python Duration: {py_duration:.4f} seconds")
    print(f"Python Throughput: {1_000_000 / py_duration:.2f} updates/sec")
    
    print("Running C++ Backend...")
    cpp_book = apexflow_cpp.L2OrderBook()
    start_time = time.perf_counter()
    cpp_book.apply_batch(cpp_updates)
    cpp_duration = time.perf_counter() - start_time
    
    print(f"C++ Duration: {cpp_duration:.4f} seconds")
    print(f"C++ Throughput: {1_000_000 / cpp_duration:.2f} updates/sec")
    
    speedup = py_duration / cpp_duration
    print(f"Speedup: {speedup:.2f}x")
    
    # Tail latency check (boundary cost per call)
    print("\nMeasuring per-update Python/C++ crossing tail latency (100k updates)...")
    tail_raw = raw_updates[:100000]
    latencies = []
    
    # Warmup
    for p, q, b in tail_raw[:1000]:
        cpp_book.apply_update(p, q, b)
        
    for p, q, b in tail_raw[1000:]:
        t0 = time.perf_counter_ns()
        cpp_book.apply_update(p, q, b)
        t1 = time.perf_counter_ns()
        latencies.append(t1 - t0)
        
    latencies.sort()
    p50 = latencies[int(len(latencies)*0.5)]
    p95 = latencies[int(len(latencies)*0.95)]
    p99 = latencies[int(len(latencies)*0.99)]
    
    print(f"Per-event Boundary Latency:")
    print(f"  p50: {p50} ns")
    print(f"  p95: {p95} ns")
    print(f"  p99: {p99} ns")

if __name__ == "__main__":
    run_benchmark()

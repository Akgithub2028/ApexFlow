import pytest
try:
    import apexflow_cpp
except ImportError:
    apexflow_cpp = None
import random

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

@pytest.mark.skipif(apexflow_cpp is None, reason="C++ backend not available")
def test_lob_differential():
    py_book = PythonL2OrderBook()
    cpp_book = apexflow_cpp.L2OrderBook()
    
    # Base price around 50000
    for _ in range(1000):
        price = random.randint(49950, 50050)
        qty = random.randint(0, 5) 
        is_bid = random.choice([True, False])
        
        py_book.apply_update(price, qty, is_bid)
        cpp_book.apply_update(price, qty, is_bid)
        
        # Verify best bid
        py_bb = None
        if py_book.bids:
            py_bb = max(py_book.bids.keys())
            
        cpp_bb = cpp_book.best_bid()
        if py_bb is None:
            assert cpp_bb is None
        else:
            assert py_bb == cpp_bb
            
        # Verify best ask
        py_ba = None
        if py_book.asks:
            py_ba = min(py_book.asks.keys())
            
        cpp_ba = cpp_book.best_ask()
        if py_ba is None:
            assert cpp_ba is None
        else:
            assert py_ba == cpp_ba

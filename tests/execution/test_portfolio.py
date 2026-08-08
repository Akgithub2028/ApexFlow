import pytest
from hypothesis import given, strategies as st
from apexflow.execution.portfolio.accounting import PortfolioAccounting

@given(
    st.lists(
        st.tuples(
            st.sampled_from(["BID", "ASK"]),
            st.floats(min_value=1.0, max_value=100000.0, allow_nan=False, allow_infinity=False),
            st.floats(min_value=0.01, max_value=10.0, allow_nan=False, allow_infinity=False),
            st.floats(min_value=0.0, max_value=10.0, allow_nan=False, allow_infinity=False)
        ),
        min_size=1, max_size=100
    ),
    st.floats(min_value=1.0, max_value=100000.0, allow_nan=False, allow_infinity=False)
)
def test_portfolio_reconciliation(trades, final_mid_price):
    portfolio = PortfolioAccounting(initial_capital=1000000.0)
    
    for side, price, qty, fee in trades:
        portfolio.process_fill(side, price, qty, fee)
        
    assert portfolio.reconcile(final_mid_price)

def test_multi_venue_hedge_portfolio_reconciliation():
    portfolio = PortfolioAccounting(initial_capital=500000.0)
    
    # 1. Primary ETP fill (Bought 2.0 BTC @ $50,000, fee = $10)
    portfolio.process_fill("BID", 50000.0, 2.0, 10.0)
    
    # 2. Multi-Venue Hedge fills (Hedged -2.0 BTC across Binance and Coinbase)
    portfolio.process_fill("ASK", 50005.0, 1.0, 5.0)  # Binance fill
    portfolio.process_fill("ASK", 50004.0, 1.0, 5.0)  # Coinbase fill
    
    # Position should be flat
    assert portfolio.state.inventory == 0.0
    
    # Net cash should equal initial + profit - fees
    # Profit = (50005 - 50000) * 1 + (50004 - 50000) * 1 = $5 + $4 = $9
    # Total fees = $10 + $5 + $5 = $20
    # Expected cash = $500,000 + $9 - $20 = $499,989.0
    assert abs(portfolio.state.cash - 499989.0) < 1e-5
    assert portfolio.reconcile(50000.0)

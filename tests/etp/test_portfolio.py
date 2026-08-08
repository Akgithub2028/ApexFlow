import pytest
from apexflow.etp.portfolio import ETPConfig, ETPPortfolio
from apexflow.orderbook.book import OrderBook
from apexflow.core.events import MarketEvent, EventType, PriceLevel

def test_etp_portfolio_initialization():
    config = ETPConfig(
        name="CryptoBasket",
        target_weights={"BTCUSDT": 0.6, "ETHUSDT": 0.4},
        initial_aum=1_000_000.0,
        management_fee_bps=100.0,
        rebalance_threshold=0.05
    )
    
    portfolio = ETPPortfolio(config)
    assert portfolio.cash == 1_000_000.0
    assert portfolio.shares["BTCUSDT"] == 0.0
    assert portfolio.shares["ETHUSDT"] == 0.0
    assert portfolio.get_aum({}) == 1_000_000.0
    assert portfolio.get_inav({}) == 1000.0

def test_etp_rebalance_and_inav():
    config = ETPConfig(
        name="CryptoBasket",
        target_weights={"BTCUSDT": 0.6, "ETHUSDT": 0.4},
        initial_aum=1_000_000.0,
        management_fee_bps=0.0, # zero fee to test pure price action
        rebalance_threshold=0.05
    )
    
    portfolio = ETPPortfolio(config)
    
    # Create mock orderbooks with deep liquidity
    ob_btc = OrderBook("BTCUSDT")
    ob_btc.apply_snapshot(MarketEvent(
        exchange="binance", symbol="BTCUSDT", event_type=EventType.SNAPSHOT,
        exchange_timestamp_ns=1, receive_timestamp_ns=1, first_update_id=1, last_update_id=1,
        bids=[PriceLevel(5000000, 10000000)], asks=[PriceLevel(5000100, 10000000)] # 100 BTC depth
    ))
    
    ob_eth = OrderBook("ETHUSDT")
    ob_eth.apply_snapshot(MarketEvent(
        exchange="binance", symbol="ETHUSDT", event_type=EventType.SNAPSHOT,
        exchange_timestamp_ns=1, receive_timestamp_ns=1, first_update_id=1, last_update_id=1,
        bids=[PriceLevel(300000, 100000000)], asks=[PriceLevel(300100, 100000000)] # 1000 ETH depth
    ))
    
    prices = {"BTCUSDT": 50000.5, "ETHUSDT": 3000.5}
    orderbooks = {"BTCUSDT": ob_btc, "ETHUSDT": ob_eth}
    
    state = portfolio.update(1000000000, prices, orderbooks)
    
    # Check that AUM is slightly lower due to crossing the spread during initial rebalance
    assert portfolio.get_aum(prices) < 1_000_000.0 
    assert portfolio.get_aum(prices) > 999_900.0
    
    # Check weights
    weights = portfolio.current_weights(prices)
    assert abs(weights["BTCUSDT"] - 0.6) < 0.01
    assert abs(weights["ETHUSDT"] - 0.4) < 0.01
    
    # Change prices
    prices["BTCUSDT"] = 100000.0 # BTC doubles
    
    # iNAV should increase
    # Pass empty orderbooks to avoid executing at the stale $50,000 orderbook bids
    state = portfolio.update(2000000000, prices, {})
    assert portfolio.get_inav(prices) > 1000.0
    
    # Weights drifted significantly, so it should have rebalanced exactly at mid price
    weights2 = portfolio.current_weights(prices)
    assert abs(weights2["BTCUSDT"] - 0.6) < 0.01
    assert abs(weights2["ETHUSDT"] - 0.4) < 0.01

def test_fee_accrual():
    config = ETPConfig(
        name="Test",
        target_weights={"BTCUSDT": 1.0},
        initial_aum=1_000_000.0,
        management_fee_bps=10000.0, # 100% per year for easy math
        rebalance_threshold=1.0
    )
    
    portfolio = ETPPortfolio(config)
    prices = {"BTCUSDT": 50000.0}
    
    # Initial state
    portfolio.update(1, prices, {})
    
    # Move forward half a year (in nanoseconds)
    half_year_ns = int((365.0 / 2) * 24 * 3600 * 1e9)
    portfolio.update(half_year_ns + 1, prices, {})
    
    # Should have lost ~half its AUM to fees
    assert portfolio.get_aum(prices) < 600_000.0
    assert portfolio.get_aum(prices) > 400_000.0

from apexflow.market_making.pricing import PricingUtility

def test_pricing_rounding():
    pricing = PricingUtility(tick_size=0.1, lot_size=0.01, min_order_size=0.05)
    
    # Bids round DOWN
    assert pricing.round_price(50000.15, "BID") == 50000.10
    assert pricing.round_price(50000.19, "BID") == 50000.10
    
    # Asks round UP
    assert pricing.round_price(50000.11, "ASK") == 50000.20
    assert pricing.round_price(50000.15, "ASK") == 50000.20
    
    # Exact prices don't move
    assert pricing.round_price(50000.10, "BID") == 50000.10
    assert pricing.round_price(50000.20, "ASK") == 50000.20
    
    # Sizes round DOWN
    assert pricing.round_size(1.055) == 1.05
    
    # Minimum size limit
    assert pricing.round_size(0.04) == 0.0

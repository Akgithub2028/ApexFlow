import pytest
import polars as pl
import os
from apexflow.validation.engine import ValidationEngine

def test_validation_engine_corrupted_data(tmp_path):
    # Create synthetic dataframe with corrupted ticks
    df = pl.DataFrame({
        "exchange": ["binance", "binance", "binance"],
        "symbol": ["BTCUSDT", "BTCUSDT", "BTCUSDT"],
        "event_type": [1, 2, 2],
        "exchange_timestamp_ns": [1000, 1005, 1002], # Timestamp regression on 3rd event
        "receive_timestamp_ns": [1001, 1006, 1003],
        "first_update_id": [1, 2, 5], # Sequence gap on 3rd event
        "last_update_id": [1, 2, 5],
        "bids_prices": [[50000], [-100], [50020]], # Negative price on 2nd event
        "bids_quantities": [[10], [5], [-1]], # Negative quantity on 3rd event
        "asks_prices": [[50010], [50015], [50025]],
        "asks_quantities": [[10], [5], [1]]
    })
    
    file_path = os.path.join(tmp_path, "corrupted.parquet")
    df.write_parquet(file_path)
    
    validator = ValidationEngine(file_path)
    report = validator.validate()
    
    assert report.events == 3
    assert report.sequence_gaps == 1
    assert report.invalid_prices == 1
    assert report.invalid_quantities == 1
    assert report.timestamp_errors == 1

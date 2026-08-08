import pytest
import polars as pl
from apexflow.microstructure.engine import BaseFeatureRecord
from apexflow.research.pipeline import PolarsFeaturePipeline

def generate_base_features() -> list[BaseFeatureRecord]:
    records = []
    # Generate 100 seconds of data, 1 event per second
    for i in range(100):
        ts = 1000_000_000_000 + i * 1_000_000_000  # 1s apart
        records.append(BaseFeatureRecord(
            timestamp_ns=ts,
            event_type=2,
            mid_price=50000.0 + i,
            microprice=50000.0 + i,
            spread=1.0,
            depth_bids_1=10, depth_asks_1=10,
            depth_bids_5=50, depth_asks_5=50,
            depth_bids_10=100, depth_asks_10=100,
            obi_1=0.0, obi_5=0.0, obi_10=0.0,
            trade_price=0, trade_quantity=0, trade_side=0
        ))
    return records

def test_no_look_ahead_bias():
    original_records = generate_base_features()
    
    # Run pipeline on original data
    pipeline_original = PolarsFeaturePipeline(original_records)
    df_orig = pipeline_original.run_pipeline()
    
    # Create mutated future data: change mid_price significantly from t=50 onwards
    mutated_records = generate_base_features()
    for i in range(50, 100):
        mutated_records[i].mid_price += 99999.0 
        
    pipeline_mutated = PolarsFeaturePipeline(mutated_records)
    df_mut = pipeline_mutated.run_pipeline()
    
    # Assert that features AT time t=40 are IDENTICAL between both dataframes,
    # proving that changing the future did not leak into the past.
    orig_t40 = df_orig.filter(pl.col("timestamp_ns") == 1000_000_000_000 + 40 * 1_000_000_000)
    mut_t40 = df_mut.filter(pl.col("timestamp_ns") == 1000_000_000_000 + 40 * 1_000_000_000)
    
    # Check all features except 'markout' (which is SUPPOSED to look ahead)
    feature_cols = ["realized_vol_10s", "signed_vol_10s", "trade_intensity_10s", "short_horizon_return_10s"]
    
    for col in feature_cols:
        val_orig = orig_t40[col][0]
        val_mut = mut_t40[col][0]
        
        # if both are null (e.g. at start), it's fine
        if val_orig is None and val_mut is None:
            continue
            
        # check floats
        if isinstance(val_orig, float):
            import math
            if math.isnan(val_orig) and math.isnan(val_mut):
                continue
            assert abs(val_orig - val_mut) < 1e-9, f"Leakage detected in {col}: {val_orig} != {val_mut}"
        else:
            assert val_orig == val_mut, f"Leakage detected in {col}: {val_orig} != {val_mut}"
            
    # Markout should change, proving the join works
    assert orig_t40["markout"][0] != mut_t40["markout"][0]

def test_feature_bounds():
    records = generate_base_features()
    # add some extreme OBIs
    records[0].depth_bids_1 = 100
    records[0].depth_asks_1 = 0
    records[0].obi_1 = 1.0 # Max bid heavy
    
    records[1].depth_bids_1 = 0
    records[1].depth_asks_1 = 100
    records[1].obi_1 = -1.0 # Max ask heavy
    
    pipeline = PolarsFeaturePipeline(records)
    df = pipeline.run_pipeline()
    
    assert df["obi_1"].max() <= 1.0
    assert df["obi_1"].min() >= -1.0
    assert df["spread"].min() >= 0.0

import polars as pl
from typing import List, Union
from apexflow.microstructure.engine import BaseFeatureRecord

class PolarsFeaturePipeline:
    def __init__(self, data: Union[str, List[BaseFeatureRecord]]):
        if isinstance(data, str):
            self.df = pl.read_parquet(data)
        elif data:
            self.df = pl.DataFrame(data)
        else:
            self.df = pl.DataFrame(schema={
                "timestamp_ns": pl.Int64, "event_type": pl.Int8, "mid_price": pl.Float64,
                "microprice": pl.Float64, "spread": pl.Float64, "depth_bids_1": pl.Int64,
                "depth_asks_1": pl.Int64, "depth_bids_5": pl.Int64, "depth_asks_5": pl.Int64,
                "depth_bids_10": pl.Int64, "depth_asks_10": pl.Int64, "obi_1": pl.Float64,
                "obi_5": pl.Float64, "obi_10": pl.Float64, "trade_price": pl.Int64,
                "trade_quantity": pl.Int64, "trade_side": pl.Int8
            })

    def run_pipeline(self, markout_ms: int = 10000) -> pl.DataFrame:
        if self.df.is_empty():
            return self.df

        df = self.df.sort("timestamp_ns")
        df = df.with_columns(
            pl.from_epoch(pl.col("timestamp_ns"), time_unit="ns").alias("datetime"),
            signed_vol=pl.when(pl.col("trade_side") == 1).then(pl.col("trade_quantity"))
                         .when(pl.col("trade_side") == 2).then(-pl.col("trade_quantity"))
                         .otherwise(0)
        )
        
        df = df.set_sorted("datetime")
        
        rolling_10s = df.rolling("datetime", period="10s").agg(
            trade_intensity_10s=pl.col("event_type").eq(3).sum(),
            signed_vol_10s=pl.col("signed_vol").sum(),
            realized_vol_10s=pl.col("mid_price").std() # simplified volatility proxy
        )
        
        # hstack the rolling features (safe because df.rolling preserves row order and length)
        df = df.with_columns(
            rolling_10s.select(["trade_intensity_10s", "signed_vol_10s", "realized_vol_10s"])
        )
        
        # Short horizon returns (backward looking 10s)
        # Using join_asof to find the mid_price exactly 10s ago
        df_past = df.select([
            (pl.col("timestamp_ns") + 10_000_000_000).alias("join_time"),
            pl.col("mid_price").alias("past_mid")
        ]).set_sorted("join_time")
        
        df = df.join_asof(
            df_past,
            left_on="timestamp_ns",
            right_on="join_time",
            strategy="backward"
        )
        
        df = df.with_columns(
            short_horizon_return_10s=pl.col("mid_price") - pl.col("past_mid")
        )
        
        # Markout labels (forward looking)
        # find the mid_price exactly markout_ms in the future
        df_future = df.select([
            (pl.col("timestamp_ns") - markout_ms * 1_000_000).alias("join_time"),
            pl.col("mid_price").alias("future_mid")
        ]).set_sorted("join_time")
        
        df = df.join_asof(
            df_future,
            left_on="timestamp_ns",
            right_on="join_time",
            strategy="forward"
        )
        
        df = df.with_columns(
            markout=pl.col("future_mid") - pl.col("mid_price")
        )
        
        # Drop temporary columns
        df = df.drop(["join_time", "past_mid", "future_mid"])
        
        # Feature versioning metadata
        df = df.with_columns(
            pl.lit("v1.0.0").alias("feature_version")
        )
        
        return df

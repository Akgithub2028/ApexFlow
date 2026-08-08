import polars as pl
from typing import List

class MarkoutPipeline:
    def __init__(self, horizons_ms: List[int] = [1, 5, 10, 50, 100, 500, 1000, 5000]):
        self.horizons_ms = horizons_ms
        
    def calculate_markouts(self, quotes_df: pl.DataFrame, events_df: pl.DataFrame) -> pl.DataFrame:
        if quotes_df.is_empty() or events_df.is_empty():
            return quotes_df
            
        # Extract just timestamp and mid_price to join
        # For L2 events, we might not have a raw mid_price column, so we might need to calculate it.
        # But assuming events_df has mid_price
        if "mid_price" not in events_df.columns:
            events_df = events_df.with_columns(
                ((pl.col("best_bid_price") + pl.col("best_ask_price")) / 2.0).alias("mid_price")
            )
            
        future_prices = events_df.select(["exchange_timestamp_ns", "mid_price"]).sort("exchange_timestamp_ns")
        result = quotes_df.sort("timestamp_ns")
        
        for h_ms in self.horizons_ms:
            h_ns = h_ms * 1_000_000
            
            target_col = f"target_ts_{h_ms}ms"
            result = result.with_columns(
                (pl.col("timestamp_ns") + h_ns).alias(target_col)
            )
            
            result = result.join_asof(
                future_prices,
                left_on=target_col,
                right_on="exchange_timestamp_ns",
                strategy="backward"
            )
            
            future_mid_col = f"future_mid_{h_ms}ms"
            result = result.rename({"mid_price": future_mid_col})
            
            result = result.with_columns(
                (pl.col(future_mid_col) - pl.col("bid_price")).alias(f"bid_markout_{h_ms}ms"),
                (pl.col("ask_price") - pl.col(future_mid_col)).alias(f"ask_markout_{h_ms}ms")
            )
            
            result = result.drop([target_col, "exchange_timestamp_ns"])
            
        return result

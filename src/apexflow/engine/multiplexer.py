import pyarrow.parquet as pq
import polars as pl
from typing import Generator, List
from apexflow.core.events import MarketEvent, EventType, PriceLevel

class MultiAssetEngine:
    def __init__(self, file_paths: List[str]):
        """
        Loads multiple parquet files, concatenates them, and sorts chronologically
        to simulate a perfectly ordered multi-venue/multi-asset feed.
        """
        dfs = [pl.read_parquet(fp) for fp in file_paths]
        if not dfs:
            raise ValueError("No files provided")
            
        self.df = pl.concat(dfs).sort("exchange_timestamp_ns")
        
    def events(self) -> Generator[MarketEvent, None, None]:
        # Convert to dictionary or list of dicts for faster iteration
        # Iterating over polars dataframe rows is slow, so we can convert to arrow or dicts
        for row in self.df.iter_rows(named=True):
            bids = [PriceLevel(p, q) for p, q in zip(row["bids_prices"], row["bids_quantities"])]
            asks = [PriceLevel(p, q) for p, q in zip(row["asks_prices"], row["asks_quantities"])]
            
            yield MarketEvent(
                exchange=row["exchange"],
                symbol=row["symbol"],
                event_type=EventType(row["event_type"]),
                exchange_timestamp_ns=row["exchange_timestamp_ns"],
                receive_timestamp_ns=row["receive_timestamp_ns"],
                first_update_id=row["first_update_id"],
                last_update_id=row["last_update_id"],
                bids=bids,
                asks=asks,
                trade_price=row.get("trade_price", 0) or 0,
                trade_quantity=row.get("trade_quantity", 0) or 0,
                trade_side=row.get("trade_side", 0) or 0,
                trade_id=row.get("trade_id", 0) or 0
            )

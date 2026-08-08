import polars as pl
from dataclasses import dataclass
from apexflow.replay.engine import ReplayEngine
from apexflow.orderbook.book import OrderBookStateError

@dataclass
class ValidationReport:
    events: int
    duplicates: int
    sequence_gaps: int
    invalid_prices: int
    invalid_quantities: int
    timestamp_errors: int
    crossed_books: int
    negative_latency: int
    missing_fields: int
    
    def display(self):
        print("## Dataset Validation")
        print()
        print(f"Events:               {self.events:,}")
        print(f"Duplicate events:     {self.duplicates:,}")
        print(f"Sequence gaps:        {self.sequence_gaps:,}")
        print(f"Invalid prices:       {self.invalid_prices:,}")
        print(f"Invalid quantities:   {self.invalid_quantities:,}")
        print(f"Timestamp errors:     {self.timestamp_errors:,}")
        print(f"Crossed books:        {self.crossed_books:,}")
        print(f"Negative latency:     {self.negative_latency:,}")
        print(f"Missing fields:       {self.missing_fields:,}")

class ValidationEngine:
    def __init__(self, file_path: str):
        self.file_path = file_path
        
    def validate(self) -> ValidationReport:
        df = pl.read_parquet(self.file_path)
        events = df.height
        
        duplicates = events - df.unique(subset=["symbol", "first_update_id", "last_update_id"]).height
        
        deltas = df.filter(pl.col("event_type") == 2)
        if deltas.height > 0:
            sequence_gaps = deltas.with_columns(
                (pl.col("first_update_id") != (pl.col("last_update_id").shift(1) + 1)).alias("is_gap")
            ).drop_nulls(subset=["is_gap"])["is_gap"].sum()
        else:
            sequence_gaps = 0

        neg_latency = df.filter(pl.col("receive_timestamp_ns") < pl.col("exchange_timestamp_ns")).height
        
        ts_reg = df.with_columns(
            (pl.col("exchange_timestamp_ns") < pl.col("exchange_timestamp_ns").shift(1)).alias("is_reg")
        ).drop_nulls(subset=["is_reg"])["is_reg"].sum()

        bids = df.select(["bids_prices", "bids_quantities"]).explode(["bids_prices", "bids_quantities"]).drop_nulls()
        asks = df.select(["asks_prices", "asks_quantities"]).explode(["asks_prices", "asks_quantities"]).drop_nulls()
        
        invalid_prices = (
            bids.filter(pl.col("bids_prices") < 0).height +
            asks.filter(pl.col("asks_prices") < 0).height
        )
        
        invalid_quantities = (
            bids.filter(pl.col("bids_quantities") < 0).height +
            asks.filter(pl.col("asks_quantities") < 0).height
        )
        
        missing_fields = df.null_count().sum_horizontal().sum()
        
        crossed_books = 0
        try:
            engine = ReplayEngine(self.file_path)
            engine.replay_book()
        except OrderBookStateError as e:
            if "Crossed book" in str(e):
                crossed_books = 1
        except Exception:
            pass
        
        return ValidationReport(
            events=events,
            duplicates=duplicates,
            sequence_gaps=sequence_gaps,
            invalid_prices=invalid_prices,
            invalid_quantities=invalid_quantities,
            timestamp_errors=ts_reg,
            crossed_books=crossed_books,
            negative_latency=neg_latency,
            missing_fields=missing_fields
        )

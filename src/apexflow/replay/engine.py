import pyarrow.parquet as pq
from typing import Generator
from apexflow.core.events import MarketEvent, EventType, PriceLevel
from apexflow.orderbook.book import OrderBook

class ReplayEngine:
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.table = pq.read_table(file_path)

    def events(self) -> Generator[MarketEvent, None, None]:
        for i in range(self.table.num_rows):
            row = {col: self.table.column(col)[i].as_py() for col in self.table.column_names}
            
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
                trade_price=row.get("trade_price", 0),
                trade_quantity=row.get("trade_quantity", 0),
                trade_side=row.get("trade_side", 0),
                trade_id=row.get("trade_id", 0)
            )

    def replay_book(self) -> OrderBook:
        ob = None
        for event in self.events():
            if ob is None:
                ob = OrderBook(event.symbol)
            if event.event_type == EventType.SNAPSHOT:
                ob.apply_snapshot(event)
            elif event.event_type == EventType.DELTA:
                ob.apply_delta(event)
        return ob

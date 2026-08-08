import os
import pyarrow as pa
import pyarrow.parquet as pq
from apexflow.core.events import MarketEvent

class ParquetWriter:
    def __init__(self, output_dir: str):
        self.output_dir = output_dir
        self.schema = pa.schema([
            ('exchange', pa.string()),
            ('symbol', pa.string()),
            ('event_type', pa.int8()),
            ('exchange_timestamp_ns', pa.int64()),
            ('receive_timestamp_ns', pa.int64()),
            ('first_update_id', pa.int64()),
            ('last_update_id', pa.int64()),
            ('bids_prices', pa.list_(pa.int64())),
            ('bids_quantities', pa.list_(pa.int64())),
            ('asks_prices', pa.list_(pa.int64())),
            ('asks_quantities', pa.list_(pa.int64())),
            ('trade_price', pa.int64()),
            ('trade_quantity', pa.int64()),
            ('trade_side', pa.int8()),
            ('trade_id', pa.int64()),
        ])
        
    def write_batch(self, events: list[MarketEvent], date_str: str):
        if not events:
            return
            
        exchange = events[0].exchange
        symbol = events[0].symbol
        
        part_dir = os.path.join(self.output_dir, f"exchange={exchange}", f"symbol={symbol}", f"date={date_str}")
        os.makedirs(part_dir, exist_ok=True)
        
        file_path = os.path.join(part_dir, f"events_{events[0].receive_timestamp_ns}.parquet")
        
        arrays = {
            'exchange': [],
            'symbol': [],
            'event_type': [],
            'exchange_timestamp_ns': [],
            'receive_timestamp_ns': [],
            'first_update_id': [],
            'last_update_id': [],
            'bids_prices': [],
            'bids_quantities': [],
            'asks_prices': [],
            'asks_quantities': [],
            'trade_price': [],
            'trade_quantity': [],
            'trade_side': [],
            'trade_id': []
        }
        
        for event in events:
            arrays['exchange'].append(event.exchange)
            arrays['symbol'].append(event.symbol)
            arrays['event_type'].append(event.event_type.value)
            arrays['exchange_timestamp_ns'].append(event.exchange_timestamp_ns)
            arrays['receive_timestamp_ns'].append(event.receive_timestamp_ns)
            arrays['first_update_id'].append(event.first_update_id)
            arrays['last_update_id'].append(event.last_update_id)
            
            arrays['bids_prices'].append([lvl.price for lvl in event.bids])
            arrays['bids_quantities'].append([lvl.quantity for lvl in event.bids])
            arrays['asks_prices'].append([lvl.price for lvl in event.asks])
            arrays['asks_quantities'].append([lvl.quantity for lvl in event.asks])
            
            arrays['trade_price'].append(event.trade_price)
            arrays['trade_quantity'].append(event.trade_quantity)
            arrays['trade_side'].append(event.trade_side)
            arrays['trade_id'].append(event.trade_id)
            
        table = pa.Table.from_arrays(
            [pa.array(arrays[k], type=self.schema.field(k).type) for k in self.schema.names],
            schema=self.schema
        )
        
        pq.write_table(table, file_path)

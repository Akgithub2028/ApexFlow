import asyncio
import json
import logging
import time
import aiohttp
import websockets
from typing import AsyncGenerator, List
from apexflow.core.events import MarketEvent, EventType, PriceLevel

logger = logging.getLogger(__name__)

class BinanceSpotAdapter:
    def __init__(self, symbol: str):
        self.symbol = symbol.lower()
        self.upper_symbol = symbol.upper()
        self.ws_url = f"wss://stream.binance.com:9443/stream?streams={self.symbol}@depth/{self.symbol}@aggTrade"
        self.rest_url = f"https://api.binance.com/api/v3/depth?symbol={self.upper_symbol}&limit=1000"
        
        self.buffer: List[tuple] = []
        self.last_update_id = -1
        self.is_synchronized = False

    def _parse_levels(self, data: List[List[str]]) -> List[PriceLevel]:
        levels = []
        for p_str, q_str in data:
            try:
                price = int(float(p_str) * 100)
                quantity = int(float(q_str) * 100000)
                levels.append(PriceLevel(price=price, quantity=quantity))
            except ValueError:
                pass
        return levels

    async def _fetch_snapshot(self) -> MarketEvent:
        async with aiohttp.ClientSession() as session:
            async with session.get(self.rest_url) as response:
                response.raise_for_status()
                data = await response.json()
                
                self.last_update_id = data["lastUpdateId"]
                
                return MarketEvent(
                    exchange="binance",
                    symbol=self.upper_symbol,
                    event_type=EventType.SNAPSHOT,
                    exchange_timestamp_ns=0, 
                    receive_timestamp_ns=time.time_ns(),
                    first_update_id=self.last_update_id,
                    last_update_id=self.last_update_id,
                    bids=self._parse_levels(data.get("bids", [])),
                    asks=self._parse_levels(data.get("asks", []))
                )

    async def run(self) -> AsyncGenerator[MarketEvent, None]:
        async for ws in websockets.connect(self.ws_url):
            try:
                self.buffer.clear()
                self.is_synchronized = False
                
                snapshot_task = asyncio.create_task(self._fetch_snapshot())
                
                while True:
                    msg = await ws.recv()
                    receive_ts = time.time_ns()
                    payload = json.loads(msg)
                    stream = payload.get("stream")
                    data = payload.get("data")
                    
                    if not stream or not data:
                        continue
                        
                    if stream.endswith("@aggTrade"):
                        yield self._create_trade_event(data, receive_ts)
                        continue
                    
                    if stream.endswith("@depth"):
                        if not self.is_synchronized:
                            self.buffer.append((data, receive_ts))
                            if snapshot_task.done():
                                snapshot_event = snapshot_task.result()
                                yield snapshot_event
                                
                                for buf_data, r_ts in self.buffer:
                                    U = buf_data["U"]
                                    u = buf_data["u"]
                                    if u <= self.last_update_id:
                                        continue
                                    if not self.is_synchronized:
                                        if U <= self.last_update_id + 1 and u >= self.last_update_id + 1:
                                            self.is_synchronized = True
                                    if self.is_synchronized:
                                        yield self._create_delta_event(buf_data, r_ts)
                                        self.last_update_id = u
                                self.buffer.clear()
                        else:
                            U = data["U"]
                            u = data["u"]
                            pu = data["pu"]
                            
                            if pu != self.last_update_id:
                                logger.error(f"Sequence gap: expected {self.last_update_id}, got {pu}. Reconnecting...")
                                break 
                                
                            yield self._create_delta_event(data, receive_ts)
                            self.last_update_id = u
                        
            except websockets.ConnectionClosed:
                logger.warning("WebSocket disconnected. Reconnecting...")
                continue
            except Exception as e:
                logger.error(f"Error in adapter: {e}")
                await asyncio.sleep(1)

    def _create_delta_event(self, data: dict, receive_ts: int) -> MarketEvent:
        E = int(data["E"]) * 1000000 
        return MarketEvent(
            exchange="binance",
            symbol=self.upper_symbol,
            event_type=EventType.DELTA,
            exchange_timestamp_ns=E,
            receive_timestamp_ns=receive_ts,
            first_update_id=data["U"],
            last_update_id=data["u"],
            bids=self._parse_levels(data.get("b", [])),
            asks=self._parse_levels(data.get("a", []))
        )

    def _create_trade_event(self, data: dict, receive_ts: int) -> MarketEvent:
        E = int(data["E"]) * 1000000 
        price = int(float(data["p"]) * 100)
        quantity = int(float(data["q"]) * 100000)
        side = 2 if data["m"] else 1 # m = True -> buyer maker -> seller taker (SELL). False -> BUY.
        
        return MarketEvent(
            exchange="binance",
            symbol=self.upper_symbol,
            event_type=EventType.TRADE,
            exchange_timestamp_ns=E,
            receive_timestamp_ns=receive_ts,
            first_update_id=data["a"], # use aggregate trade id here
            last_update_id=data["a"],
            trade_price=price,
            trade_quantity=quantity,
            trade_side=side,
            trade_id=data["a"]
        )

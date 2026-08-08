import asyncio
import time
from datetime import datetime
import typer
from typing import List
import time
from datetime import datetime
import typer
from apexflow.market_data.binance.client import BinanceSpotAdapter
from apexflow.storage.writer import ParquetWriter
from apexflow.replay.engine import ReplayEngine
from apexflow.validation.engine import ValidationEngine
from apexflow.microstructure.engine import MicrostructureEngine
from apexflow.research.pipeline import PolarsFeaturePipeline
from apexflow.research.report import generate_report

app = typer.Typer(help="ApexFlow CLI")

@app.command()
def collect(
    symbol: str = typer.Option(..., help="Symbol to collect (e.g. BTCUSDT)"),
    duration: int = typer.Option(..., help="Duration in seconds"),
    output: str = typer.Option("data/raw", help="Output directory"),
    verbose: bool = typer.Option(False, help="Verbose output")
):
    typer.echo(f"Collecting {symbol} for {duration} seconds into {output}")
    
    async def run_collect():
        adapter = BinanceSpotAdapter(symbol)
        writer = ParquetWriter(output)
        
        events = []
        start_time = time.time()
        
        try:
            async for event in adapter.run():
                events.append(event)
                if verbose and len(events) % 100 == 0:
                    typer.echo(f"Collected {len(events)} events...")
                    
                if time.time() - start_time > duration:
                    break
        except asyncio.CancelledError:
            pass
        finally:
            if events:
                date_str = datetime.now().strftime("%Y-%m-%d")
                writer.write_batch(events, date_str)
                typer.echo(f"Saved {len(events)} events to {output}")
                
    asyncio.run(run_collect())

@app.command()
def replay(
    file: str = typer.Argument(..., help="Path to parquet file"),
    verbose: bool = typer.Option(False, help="Verbose output")
):
    typer.echo(f"Replaying {file}")
    engine = ReplayEngine(file)
    ob = engine.replay_book()
    if ob and ob.is_valid:
        typer.echo(f"Replay successful. Best bid: {ob.best_bid()}, Best ask: {ob.best_ask()}")
    else:
        typer.echo("Replay ended in an invalid state.")

@app.command()
def book(
    symbol: str = typer.Option(..., help="Symbol"),
    depth: int = typer.Option(5, help="Levels of depth to display")
):
    async def get_book():
        adapter = BinanceSpotAdapter(symbol)
        from apexflow.orderbook.book import OrderBook
        ob = OrderBook(symbol.upper())
        
        async for event in adapter.run():
            if event.event_type.value == 1: 
                ob.apply_snapshot(event)
                break
        
        print("timestamp:", datetime.now().isoformat())
        print("best_bid:", ob.best_bid())
        print("best_ask:", ob.best_ask())
        print("mid:", ob.mid_price())
        print("spread:", ob.spread())
        
        bids, asks = ob.depth(depth)
        print(f"bid_depth_{depth}:", bids)
        print(f"ask_depth_{depth}:", asks)
        
    asyncio.run(get_book())

@app.command()
def validate(
    dataset: str = typer.Argument(..., help="Path to parquet file or directory")
):
    typer.echo(f"Validating dataset {dataset}")
    engine = ValidationEngine(dataset)
    report = engine.validate()
    report.display()

@app.command()
def features(
    input_file: str = typer.Argument(..., help="Raw events parquet file"),
    output_file: str = typer.Argument(..., help="Output features parquet file")
):
    typer.echo(f"Extracting features from {input_file} -> {output_file}")
    
    # 1. Base Feature Extraction via Replay
    engine = ReplayEngine(input_file)
    base_records = []
    
    # Needs a symbol to initialize. Since input_file might not have it strictly in name, 
    # we initialize it on the first event.
    micro = None
    for event in engine.events():
        if micro is None:
            micro = MicrostructureEngine(event.symbol)
        record = micro.process_event(event)
        base_records.append(record)
        
    typer.echo(f"Extracted {len(base_records)} base records.")
    
    # 2. Polars Pipeline for rolling/future features
    pipeline = PolarsFeaturePipeline(base_records)
    df = pipeline.run_pipeline()
    
    df.write_parquet(output_file)
    typer.echo(f"Feature dataset saved to {output_file}")

@app.command()
def report(
    features_file: str = typer.Argument(..., help="Path to features parquet file")
):
    typer.echo(f"Generating report for {features_file}")
    rep = generate_report(features_file)
    rep.display()

@app.command()
def etp_run(
    files: List[str] = typer.Argument(..., help="List of parquet files (e.g. btc.parquet eth.parquet)"),
    config_file: str = typer.Option(..., help="Path to ETP config JSON"),
    output: str = typer.Option("etp_states.parquet", help="Output path for ETP states")
):
    import json
    from apexflow.engine.multiplexer import MultiAssetEngine
    from apexflow.etp.portfolio import ETPConfig, ETPPortfolio
    from apexflow.orderbook.book import OrderBook

    with open(config_file, 'r') as f:
        cfg = json.load(f)
        
    config = ETPConfig(
        name=cfg["name"],
        target_weights=cfg["target_weights"],
        initial_aum=cfg["initial_aum"],
        management_fee_bps=cfg["management_fee_bps"],
        rebalance_threshold=cfg["rebalance_threshold"]
    )
    
    portfolio = ETPPortfolio(config)
    engine = MultiAssetEngine(files)
    
    orderbooks = {}
    states = []
    
    for event in engine.events():
        if event.symbol not in orderbooks:
            orderbooks[event.symbol] = OrderBook(event.symbol)
            
        ob = orderbooks[event.symbol]
        if event.event_type.value == 1:
            ob.apply_snapshot(event)
        elif event.event_type.value == 2:
            ob.apply_delta(event)
            
        prices = {sym: book.mid_price() or 0.0 for sym, book in orderbooks.items()}
        
        ready = all(prices.get(sym, 0.0) > 0 for sym in config.target_weights)
        if ready:
            state = portfolio.update(event.exchange_timestamp_ns, prices, orderbooks)
            states.append(state)
            
    if states:
        import polars as pl
        df = pl.DataFrame(states)
        df.write_parquet(output)
        typer.echo(f"Saved {len(states)} portfolio states to {output}")
    else:
        typer.echo("No valid states generated.")

@app.command()
def etp_report(
    states_file: str = typer.Argument(..., help="Path to etp_states.parquet")
):
    from apexflow.etp.analytics import NAVAnalytics
    
    analytics = NAVAnalytics(states_file)
    analytics.print_report()

if __name__ == "__main__":
    app()

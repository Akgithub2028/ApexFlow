import polars as pl
from typing import Dict

class StrategyComparator:
    def __init__(self, dfs: Dict[str, pl.DataFrame]):
        self.dfs = dfs
        
    def generate_summary(self) -> pl.DataFrame:
        results = []
        
        for name, df in self.dfs.items():
            if df.is_empty():
                continue
                
            quote_count = df.height
            avg_spread = df["spread_bps"].mean()
            median_spread = df["spread_bps"].median()
            spread_vol = df["spread_bps"].std()
            
            inv_utilization = df["inventory_ratio"].abs().mean()
            inv_vol = df["inventory_ratio"].std()
            
            rejection_rate = (df.filter(pl.col("status") == "REJECTED").height / quote_count) * 100
            
            if "bid_markout_1000ms" in df.columns:
                mean_bid_mark = df["bid_markout_1000ms"].mean()
                mean_ask_mark = df["ask_markout_1000ms"].mean()
                mean_markout = (mean_bid_mark + mean_ask_mark) / 2.0
                
                p95_bid_mark = df["bid_markout_1000ms"].quantile(0.05)
                p95_ask_mark = df["ask_markout_1000ms"].quantile(0.05)
                p95_markout = (p95_bid_mark + p95_ask_mark) / 2.0
            else:
                mean_markout = 0.0
                p95_markout = 0.0
                
            results.append({
                "Strategy": name,
                "Quote Count": quote_count,
                "Avg Spread (bps)": avg_spread,
                "Spread Vol": spread_vol,
                "Inv Util": inv_utilization,
                "Inv Vol": inv_vol,
                "Rejection %": rejection_rate,
                "Mean Markout (1s)": mean_markout,
                "P95 Markout (1s)": p95_markout
            })
            
        return pl.DataFrame(results)

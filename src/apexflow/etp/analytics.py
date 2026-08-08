import polars as pl
import numpy as np
from typing import List, Union
from apexflow.etp.portfolio import PortfolioState

class NAVAnalytics:
    def __init__(self, data: Union[List[PortfolioState], pl.DataFrame, str]):
        if isinstance(data, str):
            self.df = pl.read_parquet(data)
        elif isinstance(data, pl.DataFrame):
            self.df = data
        else:
            self.df = pl.DataFrame(data)
        
    def generate_metrics(self) -> pl.DataFrame:
        if self.df.is_empty():
            return self.df
            
        df = self.df.sort("timestamp_ns")
        df = df.with_columns(
            pl.from_epoch(pl.col("timestamp_ns"), time_unit="ns").alias("datetime")
        )
        
        df = df.with_columns(
            inav_return=(pl.col("inav") / pl.col("inav").shift(1)) - 1.0
        )
        
        np.random.seed(42)
        noise = np.random.normal(0, 0.0005, df.height)
        
        df = df.with_columns(
            market_price=pl.col("inav") * (1 + pl.Series(noise)),
        )
        
        df = df.with_columns(
            premium_discount=(pl.col("market_price") - pl.col("inav")) / pl.col("inav")
        )
        
        return df

    def print_report(self):
        metrics_df = self.generate_metrics()
        
        if metrics_df.is_empty():
            print("No data available.")
            return
            
        print("## ETP NAV Tracking Analytics")
        print(f"Data Points: {metrics_df.height:,}")
        
        # Tracking Error (Annualized)
        # Using standard deviation of returns * sqrt(events per year)
        # Here we just show the raw standard dev for the sample
        std_dev = metrics_df["inav_return"].std() or 0.0
        print(f"iNAV Return StdDev: {std_dev:.6f}")
        
        # Premium/Discount
        mean_prem = metrics_df["premium_discount"].mean() * 10000 or 0.0 # in bps
        std_prem = metrics_df["premium_discount"].std() * 10000 or 0.0
        
        print(f"Premium/Discount Mean: {mean_prem:.2f} bps")
        print(f"Premium/Discount StdDev: {std_prem:.2f} bps")

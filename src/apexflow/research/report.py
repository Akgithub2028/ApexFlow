import polars as pl
from dataclasses import dataclass

@dataclass
class FeatureReport:
    total_events: int
    version: str
    obi_mean: float
    obi_std: float
    vol_mean: float
    intensity_mean: float
    missing_markouts: int
    
    def display(self):
        print("## ApexFlow Feature Quality Report")
        print(f"Events Analyzed:   {self.total_events:,}")
        print(f"Feature Version:   {self.version}")
        print("-" * 30)
        print("### Distributions")
        print(f"OBI-1 Mean:        {self.obi_mean:.4f}")
        print(f"OBI-1 StdDev:      {self.obi_std:.4f}")
        print(f"Realized Vol Mean: {self.vol_mean:.4f}")
        print(f"Trade Intensity:   {self.intensity_mean:.2f} trades/10s window")
        print(f"Missing Markouts:  {self.missing_markouts} (expected near end of dataset)")

def generate_report(file_path: str) -> FeatureReport:
    df = pl.read_parquet(file_path)
    
    if df.height == 0:
        return FeatureReport(0, "unknown", 0.0, 0.0, 0.0, 0.0, 0)
        
    version = df["feature_version"][0]
    obi_mean = df["obi_1"].mean()
    obi_std = df["obi_1"].std() or 0.0
    vol_mean = df["realized_vol_10s"].mean() or 0.0
    intensity_mean = df["trade_intensity_10s"].mean() or 0.0
    missing_markouts = df["markout"].null_count()
    
    return FeatureReport(
        total_events=df.height,
        version=version,
        obi_mean=obi_mean,
        obi_std=obi_std,
        vol_mean=vol_mean,
        intensity_mean=intensity_mean,
        missing_markouts=missing_markouts
    )

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from component_wear.data import generate_synthetic_lifecycles

out = ROOT / "data" / "synthetic_component_wear.csv"
df = generate_synthetic_lifecycles(n_assets_per_component=55, interval_hours=50, random_state=42)
df.to_csv(out, index=False)
print(f"Wrote {len(df):,} rows across {df.component_id.nunique():,} component lifecycles to {out}")
print(df.groupby("component_type").agg(rows=("component_id", "size"), components=("component_id", "nunique")))

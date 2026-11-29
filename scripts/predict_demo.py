from pathlib import Path
import json
import sys
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from component_wear.predict import load_model_bundle, predict_component

bundle_path = ROOT / "models" / "component_wear_models.joblib"
if not bundle_path.exists():
    raise SystemExit("Trained model not found. Run: python scripts/train_models.py")
bundle = load_model_bundle(bundle_path)
snapshot = {
    "component_type": "track_chain", "material_grade": "hardened",
    "site_condition": "abrasive_soil", "operating_hours": 1450,
    "average_load_pct": 78, "load_cycles_per_100h": 1950,
    "machine_utilization_pct": 82, "operating_intensity": 1.15,
    "maintenance_events": 3,
}
result = predict_component(bundle, snapshot, step_hours=25, max_forecast_hours=12000)
print(json.dumps({k: v for k, v in result.items() if k != "forecast"}, indent=2))
forecast = result["forecast"]
forecast.to_csv(ROOT / "outputs" / "demo_wear_forecast.csv", index=False)
fig, ax = plt.subplots(figsize=(8, 4.5))
ax.plot(forecast["hours_from_now"], forecast["predicted_wear_pct_of_limit"], marker="o", ms=3)
ax.axhline(100, linestyle="--", label="Configured wear limit")
ax.set(xlabel="Operating hours from now", ylabel="Predicted wear (% of limit)",
       title="Track-chain wear forecast under constant future operating profile")
ax.grid(alpha=0.25); ax.legend(); fig.tight_layout()
fig.savefig(ROOT / "outputs" / "figures" / "demo_rul_forecast.png", dpi=160)

from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from component_wear.train import train_and_evaluate

DATA = ROOT / "data" / "synthetic_component_wear.csv"
if not DATA.exists():
    from component_wear.data import generate_synthetic_lifecycles
    frame = generate_synthetic_lifecycles()
    frame.to_csv(DATA, index=False)
else:
    import pandas as pd
    frame = pd.read_csv(DATA)
metrics = train_and_evaluate(frame, ROOT / "outputs")
print("Selected wear model:", metrics["selected_wear_model"])
print("Selected rate model:", metrics["selected_rate_model"])
print("Wear metrics:", metrics["wear_models"][metrics["selected_wear_model"]])
print("Wear-rate metrics:", metrics["wear_rate_models"][metrics["selected_rate_model"]])
print("Condition accuracy:", round(metrics["wear_condition_accuracy"], 4))
print("Artifacts: models/component_wear_models.joblib and outputs/")

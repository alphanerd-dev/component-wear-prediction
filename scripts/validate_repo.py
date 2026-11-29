"""Smoke checks for the trained project bundle."""
from pathlib import Path
import sys
import nbformat
import pandas as pd
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from component_wear.predict import load_model_bundle, predict_component

notebook = nbformat.read(ROOT / "notebooks" / "01_component_wear_prediction.ipynb", as_version=4)
nbformat.validate(notebook)
data = pd.read_csv(ROOT / "data" / "synthetic_component_wear.csv")
assert data["data_origin"].eq("synthetic_simulation").all()
assert data["component_id"].nunique() == 275
bundle = load_model_bundle(ROOT / "models" / "component_wear_models.joblib")
for component in ["brake_pad", "track_chain", "sprocket", "bucket_tooth", "cutting_edge"]:
    result = predict_component(bundle, {"component_type": component, "operating_hours": 1000})
    assert result["condition"] in {"Normal", "Moderate Wear", "Severe Wear", "Critical"}
    assert 0 <= result["predicted_wear_pct_of_limit"] <= 125
    assert len(result["forecast"]) > 0
print("Validation passed: notebook, provenance tags, model loading and all five component predictions.")

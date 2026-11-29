"""Inference helpers for a component wear/RUL model bundle."""
from __future__ import annotations
from pathlib import Path
import joblib
import pandas as pd
from .config import COMPONENTS, MATERIAL_RESISTANCE, SITE_FACTORS, condition_from_wear_pct
from .data import _exposure_factor

def load_model_bundle(path: str | Path):
    return joblib.load(path)

def prepare_snapshot(values: dict) -> dict:
    """Complete snapshot fields; approximate missing historic exposure and flag it."""
    row = dict(values)
    component_type = row.get("component_type")
    if component_type not in COMPONENTS:
        raise ValueError(f"Unsupported component_type {component_type!r}. Choose from {list(COMPONENTS)}")
    spec = COMPONENTS[component_type]
    row.setdefault("material_grade", "standard")
    row.setdefault("site_condition", "mixed_soil")
    row.setdefault("operating_hours", 0.0)
    row.setdefault("component_age_hours", row["operating_hours"])
    row.setdefault("average_load_pct", 70.0)
    row.setdefault("machine_utilization_pct", 70.0)
    row.setdefault("operating_intensity", 1.0)
    row.setdefault("load_cycles_per_100h", float(spec["cycle_reference"]))
    row.setdefault("maintenance_events", 0)
    if row["material_grade"] not in MATERIAL_RESISTANCE:
        raise ValueError(f"Unknown material_grade {row['material_grade']!r}")
    if row["site_condition"] not in SITE_FACTORS:
        raise ValueError(f"Unknown site_condition {row['site_condition']!r}")
    row.setdefault("load_cycles_total", row["load_cycles_per_100h"] * row["operating_hours"] / 100.0)
    row["exposure_history_approximated"] = "cumulative_exposure_hours" not in row
    if "cumulative_exposure_hours" not in row:
        factor = _exposure_factor(component_type, row["site_condition"], row["material_grade"],
            float(row["average_load_pct"]), float(row["load_cycles_per_100h"]),
            float(row["machine_utilization_pct"]), float(row["operating_intensity"]))
        row["cumulative_exposure_hours"] = float(row["operating_hours"]) * factor
    return row

def predict_component(bundle: dict, values: dict, step_hours: int = 25,
                       max_forecast_hours: int = 20000) -> dict:
    """Estimate wear, state and scenario-based RUL under a constant future profile."""
    if step_hours <= 0:
        raise ValueError("step_hours must be positive")
    row = prepare_snapshot(values)
    component = row["component_type"]
    spec = COMPONENTS[component]
    wear_features = bundle["wear_features"]
    rate_features = bundle["rate_features"]
    x_wear = pd.DataFrame([{k: row[k] for k in wear_features}])
    wear_pct = float(bundle["wear_model"].predict(x_wear)[0])
    wear_pct = max(0.0, min(wear_pct, 125.0))
    wear_value = wear_pct / 100.0 * spec["wear_limit"]
    regression_condition = condition_from_wear_pct(wear_pct)
    condition = str(bundle["condition_model"].predict(x_wear)[0])
    state = dict(row)
    state["wear_pct_of_limit"] = wear_pct
    forecast = []
    elapsed = 0.0
    max_steps = int(max_forecast_hours // step_hours)
    for _ in range(max_steps + 1):
        x_rate = pd.DataFrame([{k: state[k] for k in rate_features}])
        rate = max(0.0, float(bundle["rate_model"].predict(x_rate)[0]))
        forecast.append({
            "hours_from_now": elapsed, "operating_hours": float(state["operating_hours"]),
            "predicted_wear_pct_of_limit": float(state["wear_pct_of_limit"]),
            "predicted_wear_value": float(state["wear_pct_of_limit"]) / 100.0 * spec["wear_limit"],
            "predicted_wear_rate_pct_per_100h": rate,
        })
        if state["wear_pct_of_limit"] >= 100.0 or rate <= 1e-6 or elapsed >= max_forecast_hours:
            break
        remaining = 100.0 - float(state["wear_pct_of_limit"])
        delta_h = min(float(step_hours), float(max_forecast_hours) - elapsed)
        delta_pct = rate * delta_h / 100.0
        if delta_pct >= remaining:
            crossing_h = remaining / rate * 100.0
            elapsed += crossing_h
            state["wear_pct_of_limit"] = 100.0
            state["operating_hours"] += crossing_h
            state["component_age_hours"] += crossing_h
            forecast.append({
                "hours_from_now": elapsed, "operating_hours": float(state["operating_hours"]),
                "predicted_wear_pct_of_limit": 100.0,
                "predicted_wear_value": spec["wear_limit"],
                "predicted_wear_rate_pct_per_100h": rate,
            })
            break
        state["wear_pct_of_limit"] += delta_pct
        state["operating_hours"] += delta_h
        state["component_age_hours"] += delta_h
        state["load_cycles_total"] += state["load_cycles_per_100h"] * delta_h / 100.0
        state["cumulative_exposure_hours"] += _exposure_factor(
            component, state["site_condition"], state["material_grade"],
            float(state["average_load_pct"]), float(state["load_cycles_per_100h"]),
            float(state["machine_utilization_pct"]), float(state["operating_intensity"])) * delta_h
        elapsed += delta_h
    reached_limit = bool(forecast[-1]["predicted_wear_pct_of_limit"] >= 100.0)
    return {
        "component_type": component,
        "predicted_wear_pct_of_limit": wear_pct,
        "wear_limit_value": spec["wear_limit"], "wear_unit": spec["unit"],
        "predicted_wear_value": wear_value, "condition": condition,
        "wear_regression_band": regression_condition,
        "model_outputs_disagree": condition != regression_condition,
        "predicted_wear_rate_pct_per_100h": float(forecast[0]["predicted_wear_rate_pct_per_100h"]),
        "estimated_rul_operating_hours": float(elapsed) if reached_limit else None,
        "wear_limit_reached_within_forecast_horizon": reached_limit,
        "forecast_horizon_hours": max_forecast_hours,
        "exposure_history_approximated": row["exposure_history_approximated"],
        "forecast": pd.DataFrame(forecast),
        "interpretation": "Scenario estimate under the supplied constant future operating profile; not a field-validated maintenance instruction.",
    }

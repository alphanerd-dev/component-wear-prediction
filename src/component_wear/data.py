"""Physically informed synthetic lifecycle data generator.

Synthetic rows are for software development and method testing only. They are
not field measurements and should never be represented as equipment history.
"""
from __future__ import annotations
import numpy as np
import pandas as pd
from .config import COMPONENTS, MATERIAL_RESISTANCE, SITE_FACTORS

def _exposure_factor(component_type: str, site_condition: str, material_grade: str,
                     average_load_pct: float, load_cycles_per_100h: float,
                     machine_utilization_pct: float, operating_intensity: float) -> float:
    """Dimensionless use-severity factor; not a calibrated Archard model."""
    comp = COMPONENTS[component_type]
    site = SITE_FACTORS[site_condition]
    resistance = MATERIAL_RESISTANCE[material_grade]
    load = max(average_load_pct, 5.0) / 70.0
    cycles = max(load_cycles_per_100h, 1.0) / comp["cycle_reference"]
    utilization = max(machine_utilization_pct, 5.0) / 70.0
    intensity = max(operating_intensity, 0.2)
    return float(site * (load ** 1.25) * (cycles ** 0.22) *
                 (utilization ** 0.45) * intensity / resistance)

def generate_synthetic_lifecycles(n_assets_per_component: int = 55,
                                  interval_hours: int = 50,
                                  random_state: int = 42) -> pd.DataFrame:
    """Generate component-life trajectories for all five target types."""
    rng = np.random.default_rng(random_state)
    records: list[dict] = []
    site_names = list(SITE_FACTORS)
    material_names = list(MATERIAL_RESISTANCE)
    for component_type, spec in COMPONENTS.items():
        for asset_num in range(n_assets_per_component):
            component_id = f"{component_type}_{asset_num:04d}"
            asset_id = f"asset_{component_type}_{asset_num:04d}"
            material = str(rng.choice(material_names, p=[0.42, 0.32, 0.20, 0.06]))
            site = str(rng.choice(site_names, p=[0.10, 0.13, 0.27, 0.12, 0.25, 0.13]))
            base_load = float(np.clip(rng.normal(67, 12), 30, 98))
            base_util = float(np.clip(rng.normal(72, 13), 30, 98))
            base_intensity = float(np.clip(rng.normal(1.0, 0.18), 0.55, 1.55))
            cycle_base = spec["cycle_reference"] * float(rng.lognormal(0, 0.18))
            maintenance_events = 0
            total_cycles = cumulative_exposure = wear_pct = hours = 0.0
            machine_total_hours = float(rng.uniform(500, 18000))
            component_factor = float(rng.lognormal(mean=0.0, sigma=0.13))
            asset_max_steps = int(rng.integers(55, 115))
            for step in range(asset_max_steps):
                load = float(np.clip(base_load + rng.normal(0, 5.5), 25, 100))
                utilization = float(np.clip(base_util + rng.normal(0, 5.0), 20, 100))
                intensity = float(np.clip(base_intensity + rng.normal(0, 0.07), 0.45, 1.8))
                cycles_rate = float(cycle_base * rng.lognormal(0, 0.09))
                if step > 0 and rng.random() < 0.06:
                    maintenance_events += 1
                exposure = _exposure_factor(component_type, site, material, load,
                    cycles_rate, utilization, intensity)
                current_rate = spec["base_rate"] * exposure * component_factor * (
                    1.0 + 0.35 * (wear_pct / 100.0) ** 1.6)
                current_rate *= float(rng.lognormal(mean=-0.5 * 0.075**2, sigma=0.075))
                current_rate = max(current_rate, 0.05)
                records.append({
                    "asset_id": asset_id, "component_id": component_id,
                    "component_type": component_type, "material_grade": material,
                    "site_condition": site, "operating_hours": hours,
                    "component_age_hours": hours,
                    "machine_total_hours": machine_total_hours + hours,
                    "cumulative_exposure_hours": cumulative_exposure,
                    "load_cycles_total": total_cycles,
                    "load_cycles_per_100h": cycles_rate,
                    "average_load_pct": load, "machine_utilization_pct": utilization,
                    "operating_intensity": intensity, "maintenance_events": maintenance_events,
                    "wear_pct_of_limit": min(wear_pct, 125.0),
                    "wear_limit_value": spec["wear_limit"],
                    "wear_value": min(wear_pct, 125.0) / 100.0 * spec["wear_limit"],
                    "wear_unit": spec["unit"], "wear_rate_pct_per_100h": current_rate,
                    "data_origin": "synthetic_simulation",
                })
                if wear_pct >= 100.0:
                    break
                delta_h = float(interval_hours)
                delta_wear = current_rate * delta_h / 100.0
                delta_wear *= float(rng.lognormal(mean=-0.5 * 0.055**2, sigma=0.055))
                wear_pct += max(delta_wear, 0.01)
                hours += delta_h
                total_cycles += cycles_rate * delta_h / 100.0
                cumulative_exposure += exposure * delta_h
                base_load = float(np.clip(base_load + rng.normal(0.0, 0.8), 25, 98))
                base_util = float(np.clip(base_util + rng.normal(0.0, 0.6), 20, 98))
    frame = pd.DataFrame.from_records(records)
    frame["wear_condition"] = pd.cut(
        frame["wear_pct_of_limit"], bins=[-np.inf, 50, 75, 90, np.inf],
        labels=["Normal", "Moderate Wear", "Severe Wear", "Critical"], right=False,
    ).astype(str)
    return frame

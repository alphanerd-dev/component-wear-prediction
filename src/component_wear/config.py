"""Component-specific wear definitions and engineering thresholds.

Thresholds are illustrative configuration defaults, NOT OEM specifications.
Replace them with approved maintenance limits for the exact make/model/component.
"""

COMPONENTS = {
    "brake_pad": {"wear_limit": 8.0, "unit": "mm lining loss", "base_rate": 2.8, "cycle_reference": 900},
    "track_chain": {"wear_limit": 3.0, "unit": "% pitch elongation", "base_rate": 2.4, "cycle_reference": 1800},
    "sprocket": {"wear_limit": 12.0, "unit": "mm tooth-height loss", "base_rate": 3.1, "cycle_reference": 1600},
    "bucket_tooth": {"wear_limit": 45.0, "unit": "mm tip-length loss", "base_rate": 4.4, "cycle_reference": 700},
    "cutting_edge": {"wear_limit": 10.0, "unit": "mm edge-thickness loss", "base_rate": 4.0, "cycle_reference": 850},
}

SITE_FACTORS = {
    "paved": 0.75, "soft_soil": 0.85, "mixed_soil": 1.00,
    "wet_clay": 1.12, "abrasive_soil": 1.38, "rocky": 1.68,
}
MATERIAL_RESISTANCE = {
    "standard": 1.00, "hardened": 1.18,
    "premium_wear": 1.34, "ceramic_compound": 1.27,
}
CONDITION_THRESHOLDS = {
    "normal": (0.0, 50.0), "moderate_wear": (50.0, 75.0),
    "severe_wear": (75.0, 90.0), "critical": (90.0, float("inf")),
}
CATEGORICAL_FEATURES = ["component_type", "material_grade", "site_condition"]
WEAR_FEATURES = [
    "component_type", "material_grade", "site_condition", "operating_hours",
    "component_age_hours", "cumulative_exposure_hours", "load_cycles_total",
    "load_cycles_per_100h", "average_load_pct", "machine_utilization_pct",
    "operating_intensity", "maintenance_events",
]
RATE_FEATURES = WEAR_FEATURES + ["wear_pct_of_limit"]
TARGET_WEAR = "wear_pct_of_limit"
TARGET_RATE = "wear_rate_pct_per_100h"

def condition_from_wear_pct(value: float) -> str:
    """Map normalized wear to the four requested condition states."""
    if value < 50.0:
        return "Normal"
    if value < 75.0:
        return "Moderate Wear"
    if value < 90.0:
        return "Severe Wear"
    return "Critical"

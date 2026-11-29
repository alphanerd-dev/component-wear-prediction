# Component Wear Prediction System

**Version:** 0.1.0 · **Status:** Research/development baseline

Machine-learning prototype for five heavy-equipment component families: **brake pads, track chains, sprockets, bucket teeth and cutting edges**. It estimates normalized wear, local wear rate, condition state and remaining useful life (RUL) under an explicitly stated future operating scenario.

> **Evidence boundary:** This version is trained and tested on a physically informed synthetic simulator, not real fleet inspection records. Metrics measure agreement with the simulator only. They do not establish field accuracy or validate the system for a particular OEM or machine.

## Capabilities

- Component-specific wear datums and configurable illustrative discard limits.
- Wear regression as a percentage of the configured limit, convertible to engineering units.
- Wear-rate regression expressed as percentage of limit per 100 operating hours.
- Four-state classification: Normal, Moderate Wear, Severe Wear and Critical.
- Scenario-based RUL and wear-progression forecast.
- Grouped train/test split by component lifecycle to prevent observations from one lifecycle leaking across both sets.
- Field data template, data dictionary, model card and pilot-validation plan.

## Quick start

Python 3.10+ is recommended.

```bash
python -m venv .venv
# macOS/Linux
source .venv/bin/activate
# Windows PowerShell
# .venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python scripts/generate_data.py
python scripts/train_models.py
python scripts/predict_demo.py
```

Open `notebooks/01_component_wear_prediction.ipynb` for the end-to-end workflow. Commands run from the repository root. Generated synthetic data, fitted model binaries and large row-level prediction exports are not tracked in Git; run the commands above to recreate them locally in `data/`, `models/` and `outputs/`.

## Model workflow

```text
Inspection + operating history
  -> data validation and cumulative exposure features
  -> wear regression + wear-rate regression + condition classifier
  -> RUL projection under an assumed future operating profile
  -> engineer review and inspection/maintenance decision
```

Inputs include component type, material grade, site condition, operating hours, component age, cumulative exposure, load cycles, average load, utilization, operating intensity and maintenance history. See `docs/data_dictionary.md` for field definitions.

## Wear normalization and illustrative limits

The model predicts wear as a percentage of each configured limit, then converts to the configured engineering unit.

| Component | Illustrative wear datum | Limit | Unit |
|---|---|---:|---|
| Brake pad | Lining material loss | 8.0 | mm lining loss |
| Track chain | Pitch elongation | 3.0 | % pitch elongation |
| Sprocket | Tooth-height loss | 12.0 | mm tooth-height loss |
| Bucket tooth | Tip-length loss | 45.0 | mm tip-length loss |
| Cutting edge | Edge-thickness loss | 10.0 | mm edge-thickness loss |

These are software demonstration values, **not OEM maintenance limits or recommendations**. Replace them with the correct OEM/site discard specification for the exact part number and machine before field use.

Condition bands: Normal below 50%; Moderate Wear 50–less than 75%; Severe Wear 75–less than 90%; Critical 90% and above. Reaching 100% means the configured wear limit has been reached.

## Baseline results

The baseline run contains 16,265 synthetic inspection snapshots across 275 simulated component lifecycles, with an 80/20 grouped split by `component_id`. On held-out synthetic simulator data:

- Wear MAE: **4.42 percentage points of configured limit** (R² 0.949).
- Wear-rate MAE: **0.47 percentage points of limit per 100 operating hours**.
- Condition accuracy: **82.4%**; balanced accuracy **66.9%**; macro-F1 **0.679**.
- Constant-profile RUL MAE: approximately **366 operating hours**, across 1,930 eligible held-out snapshots.
- Severe recall: **52.4%**; Critical recall: **46.9%**.

Severe/Critical recall is insufficient for maintenance-critical decisions. These scores are simulator-only; they are not expected fleet performance. See `outputs/metrics_summary.md` and `outputs/metrics.json` for evaluation details.

## Engineering assumptions and limitations

The simulator varies wear with component family, site severity, material resistance, average load, cycle rate, utilization, operating intensity and an acceleration factor as wear accumulates. It is qualitatively inspired by common abrasive/sliding wear drivers but is **not a calibrated Archard wear equation**. It does not resolve contact geometry, hardness, sliding distance, lubrication, abrasive particle size, thermal effects or impact energy. Brake friction wear, undercarriage abrasion, sprocket engagement, GET impact/abrasion and cutting-edge wear must be calibrated separately.

RUL assumes the future operating profile remains like the current snapshot; it is not a probabilistic lifetime guarantee. Regression and classification are separate models and may disagree. Predictions must not replace inspection, statutory requirements, OEM procedures or engineering judgement. Brake-system predictions must never be used to defer required inspection or maintenance.

## Real-data path

The NASA Prognostics Center of Excellence milling dataset contains measured milling-insert flank wear (`VB`) and can serve as an adjacent experimental tool-wear benchmark. It is **not** data for the five target components and was not used to train this model:

- [NASA Prognostics Data Repository](https://www.nasa.gov/intelligent-systems-division/discovery-and-systems-health/pcoe/pcoe-data-set-repository/)
- [NASA Milling Wear dataset](https://data.nasa.gov/dataset/milling-wear)

A. Agogino and K. Goebel (2007), “BEST Lab, UC Berkeley Milling Data Set”, NASA Prognostics Data Repository, NASA Ames Research Center.

Before field deployment, collect inspection histories with unique installed-component IDs, measured wear at known operating hours, exact measurement datum and OEM limit, material/part specification, and preceding duty conditions. Follow `docs/field_pilot_plan.md`; begin with machine/site holdout validation and shadow-mode review by maintenance engineers.

# Model card — Component Wear Prediction System v0.1.0

## Intended use
Research prototype for wear estimation, local wear-rate estimation, component-condition classification and scenario-based RUL projection across five component families.

## Not intended for
- Autonomous maintenance decisions or automatic equipment shutdown.
- Safety-critical brake release, roadworthiness or statutory inspection decisions.
- Substitution for OEM discard limits or qualified engineering inspection.
- Claims of fleet accuracy before field validation.

## Training data and evaluation
16,265 synthetic inspection records across 275 simulated component lifecycles. No real maintenance records or measured wear readings were used. Evaluation uses a grouped 80/20 holdout by `component_id`, so records from one lifecycle cannot appear in both partitions.

Held-out simulator results: wear MAE 4.42 percentage points of limit; wear-rate MAE 0.47 percentage points per 100 h; condition accuracy 82.4%, balanced accuracy 66.9%, macro-F1 0.679; constant-profile RUL MAE 365.6 operating hours (1,930 scored snapshots). Severe recall is 52.4%; Critical recall is 46.9%.

## Model families
Random Forest and Extra Trees regressors are compared for wear and wear rate. Class-weighted Random Forest and Extra Trees classifiers are compared using macro-F1. RUL uses predicted current wear and local wear rate under a constant future operating profile.

## Limitations
- No field data, physical calibration or independent OEM/fleet validation.
- Thresholds in `src/component_wear/config.py` are illustrative, not OEM specifications.
- Distinct wear mechanisms are represented by a generic severity framework.
- Site condition is a broad categorical proxy.
- Physical inspection is required for ground-truth wear labels.
- Missing historic exposure is approximated from current conditions and flagged.
- RUL is not probabilistic and does not quantify uncertainty or shock damage.
- Regression and classification outputs can disagree; review disagreement cases.

Do not use this model to make safety-critical maintenance decisions. Conduct component-specific field calibration, machine/site holdout validation and shadow-mode review first.

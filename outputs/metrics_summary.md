# Baseline evaluation summary

**Data provenance:** synthetic simulator only; no field measurements.

- Rows: 16,265
- Component lifecycles: 275
- Grouped split: 220 train lifecycles / 55 test lifecycles
- Selected wear model: random_forest
- Selected wear-rate model: random_forest
- Selected condition classifier: random_forest

## Held-out metrics

| Task | Metric | Result |
|---|---|---:|
| Wear regression | MAE (% of configured limit) | 4.42 |
| Wear regression | RMSE (% of configured limit) | 6.34 |
| Wear regression | R² | 0.949 |
| Wear-rate regression | MAE (% of limit per 100 h) | 0.466 |
| Condition classification | Accuracy | 0.824 |
| Condition classification | Balanced accuracy | 0.669 |
| Condition classification | Macro-F1 | 0.679 |
| RUL (constant local-rate baseline) | MAE (operating hours) | 365.6 |
| RUL (constant local-rate baseline) | RMSE (operating hours) | 483.8 |

## Class recall

| Condition | Recall |
|---|---:|
| Normal | 0.954 |
| Moderate Wear | 0.727 |
| Severe Wear | 0.524 |
| Critical | 0.469 |

**Interpretation:** the wear regressor fits the synthetic simulator, but this cannot establish field accuracy. Severe/Critical recall is inadequate for safety-related maintenance decisions. Real inspection data, OEM limits, machine/site holdout validation and human review are mandatory before operational use.

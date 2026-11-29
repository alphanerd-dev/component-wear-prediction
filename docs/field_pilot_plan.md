# Field pilot plan

## Recommended first pilot
Start with one machine family and one component family—preferably **track-chain wear**—before attempting fleet-wide generalization. Use a repeatable pitch-elongation datum. Add sprocket wear only after data quality is demonstrated; do not mix their wear values or discard limits.

## Phase 1 — Measurement and data definition
1. Select a limited fleet with traceable equipment and component histories.
2. Obtain OEM part number, material grade, approved wear datum and discard threshold.
3. Assign a unique `component_id` to each installed component lifecycle.
4. At each inspection, record component age, machine hours, measured wear, procedure, uncertainty and inspection date.
5. Capture preceding operating window: site condition, average load, cycle count, utilization and operating intensity.
6. Record maintenance, adjustment, repair, damage and replacement reason as distinct events.

## Phase 2 — Data quality gates
- No duplicate lifecycle IDs across component replacements.
- Units and measurement datums are consistent within a component model.
- Hours are ordered and valid; no future information enters model features.
- Explain apparent wear reductions (measurement variation, adjustment, resurfacing, replacement or data error).
- Report missing values, sensor gaps and measurement uncertainty; never silently replace them with synthetic values.

## Phase 3 — Field model
- Establish a simple baseline using wear versus operating hours and cumulative duty exposure.
- Compare machine-learning performance with the baseline.
- Split by whole component lifecycle and reserve machine/site holdouts where possible.
- Report physical-unit and normalized wear MAE/RMSE, RUL error, warning lead time and prediction-interval coverage.
- Report Severe/Critical recall and false-negative rate separately.

## Phase 4 — Shadow deployment
Run predictions alongside normal inspections without changing maintenance decisions. Maintenance engineers should review predictions, measured wear and disagreement cases. Investigate missed high-wear cases before tuning warning thresholds. Never automate a safety decision from this prototype alone.

## Exit criteria
The asset owner, OEM requirements and maintenance authority must agree on data sufficiency, error limits, high-wear recall, false-negative tolerance, RUL uncertainty, alert lead time, monitoring and human approval.

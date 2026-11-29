# Data dictionary and measurement protocol

| Field | Description | Units / allowed values |
|---|---|---|
| `asset_id` | Machine/equipment identifier | Site-defined string |
| `component_id` | Unique installed-component lifecycle; replacement starts a new ID | String |
| `component_type` | Component family | `brake_pad`, `track_chain`, `sprocket`, `bucket_tooth`, `cutting_edge` |
| `material_grade` | Material / wear-grade group | `standard`, `hardened`, `premium_wear`, `ceramic_compound` |
| `site_condition` | Environment / ground condition | `paved`, `soft_soil`, `mixed_soil`, `wet_clay`, `abrasive_soil`, `rocky` |
| `operating_hours` | Accumulated component operating hours at inspection | h |
| `component_age_hours` | Hours since component installation | h |
| `machine_total_hours` | Total machine operating hours | h |
| `load_cycles_total` | Accumulated relevant load/braking/engagement cycles | cycles; define consistently |
| `load_cycles_per_100h` | Recent or trailing cycle rate | cycles per 100 operating hours |
| `average_load_pct` | Average load over declared sampling window | % of rated/reference load |
| `machine_utilization_pct` | Working-time share over declared window | % |
| `operating_intensity` | Engineering-defined normalized severity factor | dimensionless; document calculation |
| `maintenance_events` | Recorded maintenance events since installation | count |
| `cumulative_exposure_hours` | Integrated equivalent exposure from historic duty | equivalent h; document factor/version |
| `wear_value` | Measured material loss/elongation/dimension change | Component-specific units |
| `wear_limit_value` | Approved OEM/site discard threshold | Same unit and datum as `wear_value` |
| `wear_unit` | Measurement dimension and datum | e.g. mm lining loss, % pitch elongation |
| `measurement_method` | Instrument and procedure used | e.g. caliper, ultrasonic, chain-pitch gauge |
| `measurement_uncertainty` | Measurement uncertainty/tolerance | Same unit as wear value |
| `data_origin` | Provenance marker | `field_measurement`, `simulation`, `public_dataset` |

## Measurement protocol

1. Keep a stable `component_id` for each installed lifecycle. Replacement starts a new ID.
2. Capture inspection date, component age, machine hours, wear value and measurement uncertainty together.
3. Record the exact wear datum; “tooth wear” alone is not a repeatable measurement definition.
4. Store the OEM/site discard limit with its source document and revision.
5. Record load, cycle, utilization and site-condition windows preceding inspection; do not use future information.
6. Record adjustment, repair, lubrication, resurfacing and replacement as distinct events.
7. Keep raw sensor/CMMS records immutable and version every exposure transformation.

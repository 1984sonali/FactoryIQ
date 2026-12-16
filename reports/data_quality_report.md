# FactoryIQ — Automated Data Quality Report

## 1. AI4I 2020 Benchmark Dataset (`data/processed/ai4i_cleaned.csv`)

- **Overall Validation Status:** **PASSED**
- **Source File (untouched):** `data/raw/ai4i2020.csv`
- **Processed Output:** `data/processed/ai4i_cleaned.csv`
- **Dimensions:** `10,000` rows × `20` columns (14 standardised + 6 engineered features)
- **Failure Rate (`machine_failure == 1`):** `339` / `10,000` (`3.39%`)

### Quality & Physical Range Checks

| Check | Count / Result | Status |
|---|---:|---|
| Missing values (all columns) | 0 | PASS |
| Exact duplicate rows | 0 | PASS |
| Duplicate `udi` keys | 0 | PASS |
| Duplicate `product_id` keys | 0 | PASS |
| Invalid `product_type` values | 0 | PASS |
| Invalid binary target/mode flags | 0 | PASS |
| Rows with `process_temp_k <= air_temp_k` | 0 | PASS |
| Non-positive `rotational_speed_rpm` | 0 | PASS |
| Non-positive `torque_nm` | 0 | PASS |
| Negative `tool_wear_min` | 0 | PASS |

### Engineered Features Added (Leakage-Free Operating Features Only)
- `temp_diff_k`: `process_temp_k - air_temp_k` (range: `7.60` to `12.10 K`)
- `air_temp_c`: Ambient air temperature in °C (`22.15` to `31.35 °C`)
- `process_temp_c`: Process temperature in °C (`32.55` to `40.65 °C`)
- `power_w`: Mechanical power in Watts (`1148.44` to `10469.92 W`)
- `overstrain_index`: `torque_nm * tool_wear_min` (`0.00` to `16497.00 Nm·min`)
- `wear_stage`: Categorical tool wear stage (`Low`, `Moderate`, `High`)

---

## 2. Simulated Factory Operational Tables (`data/simulated/`)

*Note: `repair_hours` in `downtime_records.csv` is intentionally `NULL` for `Planned Maintenance` events and populated for `Unplanned Failure` events.*

| Table (`data/simulated/`) | Rows | Cols | Duplicate PKs | Unexpected Nulls | Orphan Machine FKs |
|---|---:|---:|---:|---:|---:|
| `machines.csv` | 12 | 9 | 0 | 0 | 0 |
| `production_records.csv` | 3,132 | 10 | 0 | 0 | 0 |
| `downtime_records.csv` | 311 | 10 | 0 | 0 | 0 |
| `maintenance_records.csv` | 311 | 10 | 0 | 0 | 0 |
| `quality_inspections.csv` | 1,560 | 9 | 0 | 0 | 0 |

# FactoryIQ — Dataset Documentation & Simulation Assumptions

This document strictly separates the **original benchmark dataset** (`data/raw/ai4i2020.csv`) from the **simulated factory operational datasets** (`data/simulated/*.csv`).

---

## Part A — Primary Benchmark Dataset: AI4I 2020 Predictive Maintenance Dataset

- **Official Source:** UCI Machine Learning Repository (Dataset ID 601)
  - Landing page: https://archive.ics.uci.edu/dataset/601/ai4i+2020+predictive+maintenance+dataset
  - Direct ZIP: https://archive.ics.uci.edu/static/public/601/ai4i+2020+predictive+maintenance+dataset.zip
- **Author / Citation:** Stephan Matzka (2020), *Explainable Artificial Intelligence for Predictive Maintenance Applications*, Third International Conference on Artificial Intelligence for Industries (AI4I).
- **Licence:** Creative Commons Attribution 4.0 International (**CC BY 4.0**).
- **Local Path:** `data/raw/ai4i2020.csv` (reproducible via `python src/data_processing/download_data.py`; raw CSV is excluded from Git via `.gitignore`).
- **Nature of Data:** Synthetic benchmark dataset designed to model realistic industrial milling machine operating states. **It is not actual factory telemetry.**
- **Prediction Scope Limitation:** Rows are independent operating observations (not time-indexed run-to-failure sequences). Therefore, ML models trained on AI4I classify failure-labelled operating states and **do not** claim to predict failures hours or days in advance.

### Verified Profile (`ai4i2020.csv`)
- **Rows:** 10,000 | **Columns:** 14 | **Missing values:** 0 | **Duplicate rows:** 0
- **Product Quality Variants (`Type`):** `L` = 6,000 (60.00%), `M` = 2,997 (29.97%), `H` = 1,003 (10.03%)
- **Target Variable (`Machine failure`):**
  - `0` (No Failure): 9,661 rows (96.61%)
  - `1` (Failure): 339 rows (3.39%) — strongly imbalanced (~28.5 : 1)
- **Failure-Mode Columns (NEVER use as ML input features — target leakage):**
  - `TWF` (Tool Wear Failure): 46
  - `HDF` (Heat Dissipation Failure): 115
  - `PWF` (Power Failure): 95
  - `OSF` (Overstrain Failure): 98
  - `RNF` (Random Failure): 19
- **Documented Benchmark Quirks:**
  - 9 rows have `Machine failure == 1` while all five failure-mode flags are `0`.
  - 18 rows have `RNF == 1` while `Machine failure == 0` (independent random failure flag in the UCI generator).

### Data Dictionary (AI4I 2020)

| Raw Column | Type | Description |
|---|---|---|
| `UDI` | `int64` | Unique row identifier (`1` to `10000`) |
| `Product ID` | `str` | Quality prefix (`L`, `M`, or `H`) + serial number |
| `Type` | `str` | Product quality variant (`L` = Low, `M` = Medium, `H` = High) |
| `Air temperature [K]` | `float64` | Ambient air temperature in Kelvin (`295.3` – `304.5 K`) |
| `Process temperature [K]` | `float64` | Machine process temperature in Kelvin (`305.7` – `313.8 K`) |
| `Rotational speed [rpm]` | `int64` | Spindle rotational speed (`1168` – `2886 rpm`) |
| `Torque [Nm]` | `float64` | Shaft torque (`3.8` – `76.6 Nm`) |
| `Tool wear [min]` | `int64` | Cumulative tool wear in minutes (`0` – `253 min`) |
| `Machine failure` | `int64` | Binary target: `1` if machine failed, else `0` |
| `TWF`, `HDF`, `PWF`, `OSF`, `RNF` | `int64` | Failure-mode indicator flags (excluded from ML inputs) |

---

## Part B — Simulated Factory Operational Datasets (`data/simulated/`)

> **Transparency Notice:** Every table in `data/simulated/` is **SIMULATED** (`data_source = "SIMULATED"`) using a deterministic script (`src/data_processing/generate_simulated_data.py`, `RANDOM_SEED = 42`). They exist strictly to demonstrate relational MySQL design, operational KPIs (including event-based MTBF/MTTR), maintenance cost analysis, and BI dashboards. Findings from simulated tables are always reported separately from AI4I benchmark findings.

### Tables Generated

| File | Rows | Granularity | Primary Key | Foreign Key(s) |
|---|---:|---|---|---|
| `machines.csv` | 12 | 1 row per machine | `machine_id` | — |
| `production_records.csv` | 3,132 | 1 row per machine per workday (2025) | `production_id` | `machine_id` |
| `downtime_records.csv` | 311 | 1 row per downtime event (2025) | `downtime_id` | `machine_id` |
| `maintenance_records.csv` | 311 | 1 row per maintenance work order (2025) | `maintenance_id` | `machine_id`, `downtime_id` |
| `quality_inspections.csv` | 1,560 | 1 row per batch QC inspection (every 2 workdays, 2025) | `inspection_id` | `machine_id` |

### Documented Generation Assumptions (`RANDOM_SEED = 42`)
1. **Plant Layout (`machines.csv`):** 12 machines (`MCH-01` to `MCH-12`) across 3 production lines (`Line-A`, `Line-B`, `Line-C`, 4 machines each), spanning install years `2017`–`2023`, machine types (`CNC Milling`, `CNC Turning`, `Precision Grinding`), criticality levels (`High`, `Medium`, `Low`), hourly downtime cost (`$480`–`$1,150/hr`), and inspection cost (`$130`–`$250`).
2. **Production Schedule (`production_records.csv`):** All 261 business days in calendar year `2025`, two 8-hour shifts (`16.0` scheduled hours/day). Older machines are modelled with slightly lower baseline utilisation and efficiency to create realistic fleet variation.
3. **Downtime & Reliability Events (`downtime_records.csv`):**
   - **Unplanned Failures:** Poisson-sampled per machine scaling with machine age, with explicit `start_timestamp`, `end_timestamp`, `downtime_hours`, and `repair_hours` (gamma-distributed, `0.75`–`8.5` hrs). These event logs properly support **MTBF** and **MTTR** without deriving them from AI4I sensor rows.
   - **Planned Maintenance:** 12 monthly preventive maintenance events per machine (`1.0`–`2.5` hrs each, `repair_hours` left `NULL`).
4. **Maintenance Costs (`maintenance_records.csv`):** Every unplanned failure links 1-to-1 to a `Corrective` work order (`labor_cost_usd` at `$75`–`$115/hr` + `parts_cost_usd` scaled modestly by age). Every scheduled service links to a `Preventive` work order with lower parts and labour costs.
5. **Quality Inspections (`quality_inspections.csv`):** Sampled every 2 business days (`80`–`159` units inspected per batch). Defect counts are binomially sampled with baseline rates varying by production line (`Line-A`: 1.6%, `Line-B`: 3.1%, `Line-C`: 2.2%) and machine age.

# FactoryIQ — Power BI Desktop Construction Guide

> **Note on `.pbix` status:** Power BI Desktop `.pbix` files are built interactively in the Power BI Desktop GUI. All underlying analytical tables, relationships, DAX measures, and visual specifications have been prepared and validated here so you can assemble and save `dashboards/FactoryIQ_Dashboard.pbix` in ~15–20 minutes.

---

## 1. Connecting Data in Power BI Desktop

You have **two clean options**:
- **Option A (Fastest — Ready-to-load CSVs):** Open Power BI Desktop → **Get Data → Text/CSV** and import all 9 CSVs from `dashboards/powerbi_exports/`.
- **Option B (Live MySQL Connection):** Open Power BI Desktop → **Get Data → MySQL database** → Server: `localhost`, Database: `factoryiq` → select `machines` and the 6 `vw_*` views + `machine_sensor_data` (and import `inspection_priority_list.csv` from `data/processed/`).

---

## 2. Star Schema Data Model Relationships

In **Model View**, verify these clean **1-to-Many (Single Direction)** relationships:

```mermaid
erDiagram
    dim_machines ||--|| fact_machine_performance : machine_id
    dim_machines ||--o{ fact_maintenance_expenditure : machine_id
    dim_machines ||--o{ fact_downtime_analysis : machine_id
    dim_machines ||--o{ fact_quality_performance : machine_id
    dim_machines ||--|| fact_inspection_priority : machine_id
```

- **Important Separation Rule:** Leave `fact_ai4i_sensor_data` as an **unlinked standalone table** in Model View. Because AI4I 2020 is a separate synthetic benchmark dataset, keeping it unlinked prevents accidental cross-filtering with the simulated 12-machine fleet!
- Create a blank measure table (`Home → Enter Data → Name: _Measures`) and paste the measures from `dashboards/dax_measures.dax`.

---

## 3. Consistent Visual Design Theme

- **Canvas:** 16:9 (`1280 × 720`), light neutral background (`#F8FAFC`), white cards (`#FFFFFF`) with subtle `1px` border (`#E2E8F0`) and `8px` rounded corners.
- **Typography:** `Segoe UI` — Page Title `18 pt Bold`, Card KPI `24 pt Bold`, Visual Title `12 pt Semibold`, Labels `10 pt`.
- **Colour Palette:**
  - Primary Navy: `#1D3557`
  - Teal (Healthy / Normal): `#2A9D8F`
  - Amber (Medium Risk / Warning): `#F4A261`
  - Coral Red (High Risk / Failure / Corrective): `#E76F51`
  - Slate Neutral: `#64748B`

---

## 4. Page-by-Page Layout Specification

### PAGE 1 — EXECUTIVE OVERVIEW
- **Header Banner:** `FactoryIQ — Executive Manufacturing Overview` + subtitle noting `Simulated 2025 Fleet (12 Machines)` and `AI4I 2020 Benchmark`.
- **Top Slicers:** `dim_machines[production_line]`, `dim_machines[criticality]`.
- **Top KPI Card Row (6 Cards):**
  1. `Total Actual Production` (`568,339`)
  2. `Production Efficiency %` (`90.01%`)
  3. `Defect Rate %` (`2.71%`)
  4. `Total Maintenance Cost` (`$228.4K`)
  5. `Total Downtime Hours` (`809.0 hrs`)
  6. `AI4I Failure Rate %` (`3.39%` — *Benchmark*)
- **Middle Charts (2 Side-by-Side):**
  - Left: **Clustered Bar Chart** — `Production Efficiency %` & `Machine Utilisation %` by `production_line`.
  - Right: **Stacked Column Chart** — `Corrective Maintenance Cost` vs. `Preventive Maintenance Cost` by `production_line`.
- **Bottom Table:** `Machine Summary` (`machine_id`, `machine_name`, `production_line`, `criticality`, `unplanned_failure_count`, `mtbf_hours`, `mttr_hours`, `total_maint_cost_usd`, `defect_rate_pct`).

---

### PAGE 2 — MACHINE PERFORMANCE
- **Slicers:** `fact_ai4i_sensor_data[product_type]`, `fact_ai4i_sensor_data[wear_stage]`, `dim_machines[production_line]`.
- **Visuals (2 × 2 Grid):**
  1. **Clustered Bar Chart (Simulated Fleet):** `unplanned_failure_count` by `machine_name` sorted descending, coloured by `criticality`.
  2. **Column Chart (AI4I Benchmark):** `AI4I Failure Rate %` by `product_type` (`L`, `M`, `H`) and `wear_stage`.
  3. **Scatter Plot (AI4I Benchmark):** X = `rotational_speed_rpm`, Y = `torque_nm`, Legend = `machine_failure` (`0` Teal, `1` Coral Red) — shows exact physical failure clusters.
  4. **Box / Column Comparison (AI4I Benchmark):** `AI4I Avg Temp Diff (K)` and `AI4I Avg Torque (Nm)` split by `machine_failure` (`0` vs `1`).

---

### PAGE 3 — MAINTENANCE & COST
- **Slicers:** `dim_machines[production_line]`, `fact_maintenance_expenditure[maintenance_type]`, `fact_inspection_priority[risk_tier]`.
- **Top KPI Cards (5 Cards):** `Total Maintenance Cost`, `Corrective Cost Share %` (`80.89%`), `Fleet MTBF (Hours)` (`253.1 hrs`), `Fleet MTTR (Hours)` (`3.37 hrs`), `High Risk Machines` (`3`).
- **Middle Charts:**
  - Left: **Line & Stacked Column Chart** — Monthly Maintenance Cost (`year_month_str`) stacked by `maintenance_type` (`Corrective` vs `Preventive`).
  - Right: **Horizontal Bar Chart** — `total_downtime_hours` by `failure_reason` (filtered to `Unplanned Failure`).
- **Bottom Table (Actionable Decision Support):** `Machine Inspection Priority` from `fact_inspection_priority` (`inspection_rank`, `machine_id`, `production_line`, `criticality`, `predicted_failure_prob`, `risk_tier`, `priority_score`, `expected_risk_exposure_usd`, `capacity_schedule_slot`, `sensor_drivers`). Apply conditional background formatting on `risk_tier` (Red = High, Amber = Medium, Green = Low).

---

### PAGE 4 — PRODUCTION & QUALITY
- **Slicers:** `fact_production_efficiency[production_line]`, `fact_production_efficiency[year_month_str]`.
- **Top KPI Cards (4 Cards):** `Total Planned Production`, `Total Actual Production`, `Production Efficiency %`, `Defect Rate %`.
- **Middle Charts:**
  - Left: **Combo Chart** — `planned_units` & `actual_units` (columns) + `Monthly Efficiency %` (line) by `year_month_str`.
  - Right: **Line Chart** — `Monthly Defect Rate %` trend over `year_month_str` split by `production_line`.
- **Bottom Visuals:**
  - Left: **Clustered Bar Chart** — `defect_rate_pct` by `machine_name` (top-to-bottom).
  - Right: **Matrix / Summary Card** — Line-level scorecard comparing `Line-A`, `Line-B`, and `Line-C`.

---

## 5. Saving & Portfolio Screenshots
1. Save the completed file as `dashboards/FactoryIQ_Dashboard.pbix`.
2. Export clean screenshots of all 4 pages into `dashboards/screenshots/` so they can be embedded in `README.md`.

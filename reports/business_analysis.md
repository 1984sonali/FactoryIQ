# FactoryIQ — Manufacturing KPI & Business Analysis Report

> **Data Transparency Notice:** This report strictly separates findings from the **AI4I 2020 Synthetic Benchmark Dataset** (`data/processed/ai4i_cleaned.csv`) from findings derived from the **SIMULATED Factory Operational Datasets** (`data/simulated/*.csv`, calendar year 2025). Do not interpret simulated fleet figures as real-world factory performance.

---

## 1. Manufacturing KPI Catalogue

| KPI | Definition | Formula | Business Meaning | Data Source |
|---|---|---|---|---|
| **Machine Failure Rate (AI4I Benchmark)** | Share of operating sensor observations labelled as machine failure. | `(Count of machine_failure = 1 / Total AI4I observations) * 100` | Measures baseline failure prevalence across operating regimes in the AI4I benchmark. | AI4I 2020 Benchmark (`ai4i_cleaned.csv`) |
| **Production Efficiency** | Ratio of actual units produced to planned production targets. | `(SUM(actual_units) / SUM(planned_units)) * 100` | Shows how reliably machines and production lines hit daily output plans. | SIMULATED (`production_records.csv`) |
| **Defect Rate** | Percentage of inspected units failing quality standards. | `(SUM(defect_units) / SUM(units_inspected)) * 100` | Tracks scrap, rework exposure, and process quality stability. | SIMULATED (`quality_inspections.csv`) |
| **Machine Utilisation** | Percentage of scheduled operating hours that machines actually ran. | `(SUM(actual_run_hours) / SUM(scheduled_hours)) * 100` | Measures asset capacity usage versus available shift time. | SIMULATED (`production_records.csv`) |
| **Downtime Rate** | Percentage of scheduled hours lost to planned and unplanned downtime. | `(SUM(downtime_hours) / SUM(scheduled_hours)) * 100` | Quantifies direct schedule loss caused by breakdowns and service stops. | SIMULATED (`downtime_records.csv` + `production_records.csv`) |
| **Maintenance Cost** | Total labour and spare-parts expenditure across Preventive and Corrective work orders. | `SUM(labor_cost_usd + parts_cost_usd)` | Identifies reactive cost hotspots and preventive vs. corrective budget mix. | SIMULATED (`maintenance_records.csv`) |
| **Mean Time Between Failures (MTBF)** | Average operating hours achieved between unplanned machine failures. | `SUM(actual_run_hours) / COUNT(Unplanned Failure events)` | Core equipment reliability indicator; higher MTBF means longer uninterrupted runs. | SIMULATED event history (`production_records.csv` + `downtime_records.csv`) |
| **Mean Time To Repair (MTTR)** | Average repair duration for unplanned machine failures. | `AVG(repair_hours) WHERE downtime_category = 'Unplanned Failure'` | Measures maintenance responsiveness and maintainability; lower MTTR cuts downtime cost. | SIMULATED event history (`downtime_records.csv`) |

---

## 2. Part A — Findings from the AI4I 2020 Benchmark Dataset

- **Observed Failure Rate:** **3.39%** (`339` failures out of `10,000` observations; 95% Wilson CI: `[3.05%, 3.76%]`).
- **Dominant Failure Modes:** Heat Dissipation (`HDF`: 115), Overstrain (`OSF`: 98), Power (`PWF`: 95), Tool Wear (`TWF`: 46), Random (`RNF`: 19).
- **Product Quality Variant Impact:** Low-quality (`L`) runs experience **3.92%** failure rate vs. Medium (`M`, **2.77%**) and High (`H`, **2.09%**).
- **Tool Wear Inflection Point:** Observations with tool wear `> 160 min` have a **6.80%** failure rate — over **3×** higher than `0–80 min` (**2.20%**) and `81–160 min` (**2.19%**).
- **Reliability Metric Boundary:** MTBF and MTTR are **not** computed from AI4I because AI4I rows are independent operating snapshots without failure/repair event timestamps.

---

## 3. Part B — Findings from the SIMULATED Operational Fleet (2025)

### Plant-Wide Executive KPI Summary (SIMULATED)

| Metric | Value |
|---|---:|
| Total Planned Production | 631,397 units |
| Total Actual Production | 568,339 units |
| **Production Efficiency** | **90.01%** |
| **Machine Utilisation** | **84.36%** |
| **Downtime Rate** | **1.61%** (808.97 hrs total; 563.59 hrs unplanned) |
| **Unplanned Failures** | **167** events |
| **Fleet MTBF** | **253.14 run hrs / failure** |
| **Fleet MTTR** | **3.37 hrs / repair** |
| **Defect Rate** | **2.71%** (5,031 defects / 185,798 inspected) |
| **Total Maintenance Cost** | **\$228,419.39** (Corrective: \$184,774.62 [80.9%] vs. Preventive: \$43,644.77) |
| **Estimated Downtime Cost** | **\$521,543.52** |

---

## 4. Answers to Core Management Questions (SIMULATED Fleet)

### Q1. Which machines have the highest failure counts and lowest reliability (MTBF)?
Older high-criticality mills — led by **MCH-07 (CNC Lathe B3, Line-B)** with **23 unplanned failures** and MTBF of **150.35 hrs** — account for the steepest reliability losses:

| machine_id | machine_name | production_line | install_year | criticality | unplanned_failure_count | mtbf_hours | mttr_hours | total_downtime_cost_usd |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| MCH-07 | CNC Lathe B3 | Line-B | 2,019 | Medium | 23 | 150.35 | 3.63 | 63,147.35 |
| MCH-06 | CNC Mill B2 | Line-B | 2,017 | High | 17 | 196.40 | 3.93 | 85,759.50 |
| MCH-11 | Grinder C3 | Line-C | 2,019 | Low | 17 | 203.30 | 3.50 | 33,528.25 |
| MCH-05 | CNC Mill B1 | Line-B | 2,018 | High | 16 | 212.08 | 4.07 | 79,454.10 |
| MCH-09 | CNC Mill C1 | Line-C | 2,020 | High | 16 | 220.69 | 3.81 | 66,793.37 |

### Q2. Which production lines have the highest defect rates and lowest efficiency?
**Line-B** exhibits the highest defect rate (**3.91%**) and lowest production efficiency (**87.64%**), driven by its older machine fleet:

| production_line | machines | actual_units | efficiency_pct | utilisation_pct | defect_rate_pct | unplanned_failures | maint_cost_usd |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Line-B | 4 | 184,129 | 87.64 | 81.28 | 3.91 | 71 | 98,226.75 |
| Line-C | 4 | 191,410 | 90.84 | 85.18 | 2.51 | 57 | 78,922.39 |
| Line-A | 4 | 192,800 | 91.55 | 86.62 | 1.71 | 39 | 51,270.25 |

### Q3. Which machines require the most maintenance spend?
Corrective maintenance represents **80.9%** of total maintenance expenditure. The top 5 highest-cost machines are:

| machine_id | machine_name | production_line | maintenance_work_orders | corrective_maint_cost_usd | preventive_maint_cost_usd | total_maint_cost_usd |
| --- | --- | --- | --- | --- | --- | --- |
| MCH-07 | CNC Lathe B3 | Line-B | 35 | 26,489.36 | 3,655.47 | 30,144.83 |
| MCH-09 | CNC Mill C1 | Line-C | 28 | 20,185.58 | 3,449.50 | 23,635.08 |
| MCH-11 | Grinder C3 | Line-C | 29 | 19,666.04 | 3,882.46 | 23,548.50 |
| MCH-06 | CNC Mill B2 | Line-B | 29 | 19,649.00 | 3,830.99 | 23,479.99 |
| MCH-05 | CNC Mill B1 | Line-B | 28 | 19,441.55 | 3,379.06 | 22,820.61 |

### Q4. Where is unplanned production time being lost?
**Heat Dissipation Fault** is the single largest source of unplanned downtime (**190.62 hours** across **56 events**):

| failure_reason | events | hours_lost | avg_repair_hrs | est_cost_usd |
| --- | --- | --- | --- | --- |
| Heat Dissipation Fault | 56 | 190.62 | 3.40 | 162,526.40 |
| Mechanical Overstrain | 37 | 134.30 | 3.63 | 106,317.70 |
| Power Supply Fault | 36 | 122.88 | 3.41 | 100,779.00 |
| Tool Wear Failure | 38 | 115.79 | 3.05 | 85,411.10 |

### Q5. Which operational areas need immediate improvement?
1. **Shift from Reactive to Condition-Based Maintenance on Line-B:** Corrective work orders drive 80.9% of maintenance spend. Focusing condition monitoring and proactive tool changes on older Line-B assets (`MCH-05`, `MCH-06`, `MCH-08`) targets the largest combined downtime and maintenance cost pool.
2. **Enforce Proactive Tool-Wear Limits (AI4I Benchmark Insight):** Because AI4I failure risk more than triples above `160 min` of tool wear (6.80% vs. 2.20%), implementing automated tool-wear alerts around `150–160 min` is the clearest preventive lever.
3. **Cooling & Load Monitoring (`HDF`, `OSF`, `PWF`):** Heat dissipation and mechanical overstrain dominate both the AI4I failure modes and the simulated downtime hours; monitoring `temp_diff_k` and `overstrain_index` directly addresses the top root causes.
4. **Targeted Quality Audits on Line-B:** Pairing dimensional-tolerance checks with maintenance interventions on Line-B addresses the plant's highest defect rate (3.91%).

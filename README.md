# FactoryIQ — Smart Manufacturing & Predictive Operations Intelligence Platform

> An end-to-end Data Analytics, Business Intelligence, SQL, and Predictive Maintenance portfolio platform built with **Python, MySQL, Scikit-learn, SHAP, Power BI, and Streamlit**.

---

## 1. Project Overview

**FactoryIQ** is a connected smart manufacturing analytics platform designed to help operations managers, reliability engineers, and quality teams monitor equipment health, quantify plant KPIs, classify high-risk operating states, and prioritise maintenance inspections under real team capacity constraints.

Rather than a standalone notebook or isolated dashboard, FactoryIQ connects every layer of the modern analytics lifecycle:
- Reproducible Python ingestion, data quality validation, and physics-based feature engineering
- A normalised **MySQL 8.0** relational database (`factoryiq`) with CTE-based analytical views (zero join multiplication)
- Exploratory Data Analysis (EDA) and statistical hypothesis testing (SciPy & Statsmodels)
- Imbalance-aware Machine Learning classification with **SHAP** explainability
- A financial & capacity-constrained **Maintenance Decision-Support** engine
- Star-Schema **Power BI** analytical exports, DAX measures, and a 4-page build guide
- A live 5-page **Streamlit + Plotly** interactive web application
- An automated **Pytest** verification suite

---

## 2. Business Problem

Unplanned machine breakdowns, reactive maintenance spending, and quality defects erode manufacturing throughput and operating margins. Plant leadership needs a unified decision-support system to answer:
1. Which operating sensor regimes are most strongly linked to machine failure?
2. Which machines and production lines suffer the highest failure counts, defect rates, and maintenance expenditure?
3. How should a capacity-constrained maintenance team prioritise weekly inspections to maximise avoided downtime exposure?

---

## 3. Objectives

1. Monitor machine performance and operating sensor conditions.
2. Analyse production efficiency, planned vs. actual output, and machine utilisation.
3. Identify statistically significant failure patterns and root-cause regimes.
4. Classify failure-labelled operating states using interpretable Machine Learning.
5. Quantify maintenance costs, downtime, defect rates, and event-based **MTBF / MTTR**.
6. Prioritise machine inspections using failure probability, criticality, downtime impact, inspection cost, and team capacity.
7. Deliver clear, transparent, interview-ready business recommendations.

---

## 4. Dataset Sources & Data Transparency

| Source | Location | Records | Nature & Licence |
|---|---|---:|---|
| **AI4I 2020 Predictive Maintenance Dataset** | `data/raw/ai4i2020.csv` → `data/processed/ai4i_cleaned.csv` | `10,000` | Official UCI synthetic benchmark dataset ([UCI ID 601](https://archive.ics.uci.edu/dataset/601/ai4i+2020+predictive+maintenance+dataset), Matzka 2020, **CC BY 4.0**). *Not live factory telemetry.* |
| **Simulated Factory Operational Tables (2025)** | `data/simulated/*.csv` (`machines`, `production_records`, `downtime_records`, `maintenance_records`, `quality_inspections`) | `5,326` across 5 tables | Deterministically generated (`RANDOM_SEED = 42`, tagged `data_source = "SIMULATED"`) to model relational SQL, KPIs, and event-level MTBF/MTTR. |

- Full data dictionary and all simulation assumptions are documented in [data/DATASET_DOCUMENTATION.md](data/DATASET_DOCUMENTATION.md).
- Benchmark findings (AI4I 2020) and simulated operational fleet findings are **strictly separated** across SQL views, reports, Power BI, and Streamlit.

---

## 5. Technology Stack

| Layer | Technology |
|---|---|
| Programming & ETL | Python 3.11, Pandas, NumPy |
| Visualisation | Matplotlib, Seaborn, Plotly |
| Database & SQL | MySQL 8.0, MySQL Workbench, SQLAlchemy, PyMySQL |
| Analysis & Statistics | Jupyter Notebook, SciPy, Statsmodels |
| Machine Learning & XAI | Scikit-learn, SHAP, Joblib |
| Business Intelligence | Power BI Desktop (Star-Schema exports + DAX) |
| Web Application | Streamlit |
| Quality & Version Control | Pytest, Git, GitHub |

---

## 6. System Architecture

```mermaid
flowchart LR
    A["UCI AI4I 2020 CSV (Benchmark)"] --> C["Python ETL & Feature Eng."]
    B["Simulated Operational CSVs"] --> D["MySQL 8.0 (factoryiq + 6 vw_* views)"]
    C --> D
    C --> E["Jupyter EDA & Stats (01-04)"]
    C --> F["ML Training & SHAP (train.py)"]
    F --> G["Saved Model (joblib)"]
    G --> H["Decision Support Layer"]
    D --> H
    D --> I["Power BI Exports & DAX"]
    H --> I
    G --> J["Streamlit Web App (5 pages)"]
    H --> J
    D --> J
```

---

## 7. Database Design (`factoryiq`)

Defined in [database/schema.sql](database/schema.sql) and [database/views.sql](database/views.sql):
- **6 InnoDB Tables:** `machine_sensor_data` (`10,000` rows, standalone benchmark) + 5 relational operational tables (`machines`, `production_records`, `downtime_records`, `maintenance_records`, `quality_inspections`) linked via strict foreign keys.
- **6 Analytical Views:** `vw_machine_performance`, `vw_production_efficiency`, `vw_failure_analysis`, `vw_maintenance_expenditure`, `vw_downtime_analysis`, `vw_quality_performance`.
- **Fan-Out Prevention:** `vw_machine_performance` pre-aggregates each fact table by `machine_id` inside separate CTEs before joining to `machines`, verified to have **0.0000** discrepancy against raw totals.

---

## 8. Analytical Methodology

- **EDA ([03_exploratory_analysis.ipynb](notebooks/03_exploratory_analysis.ipynb)):** Visualised class imbalance, failure modes, product-type & tool-wear failure rates, sensor box plots/histograms, torque-vs-RPM & torque-vs-wear scatter regimes, correlation heatmap, and IQR outlier behaviour (retaining extreme sensor values because they carry critical failure signal).
- **Statistical Testing ([04_statistical_analysis.ipynb](notebooks/04_statistical_analysis.ipynb)):** Welch's t-tests, Mann–Whitney U tests, Cohen's *d*, Chi-square tests of independence, 95% Wilson confidence intervals, and `statsmodels` Logistic Regression.
- **KPI Engineering ([src/business_logic/kpis.py](src/business_logic/kpis.py) & [reports/business_analysis.md](reports/business_analysis.md)):** Implemented all 8 KPIs with verified Python-vs-MySQL agreement (`0.0000` max diff). MTBF (`253.14 hrs`) and MTTR (`3.37 hrs`) are computed strictly from event-level simulated logs — never from AI4I sensor snapshots.

---

## 9. Machine Learning Methodology

- **Leakage Guardrail:** Only operating inputs available at observation time (`product_type`, `air_temp_k`, `process_temp_k`, `rotational_speed_rpm`, `torque_nm`, `tool_wear_min`) plus 3 physics-engineered features (`temp_diff_k`, `power_w`, `overstrain_index`) are used. All 5 failure-mode columns (`twf`, `hdf`, `pwf`, `osf`, `rnf`) and IDs are strictly excluded and verified by automated tests.
- **Validation:** Stratified 80/20 train/test split (`8,000 / 2,000`) + Stratified 5-Fold Cross-Validation inside `sklearn` Pipelines.
- **Imbalance-Aware Selection:** Models are compared on **PR-AUC**, **ROC-AUC**, **Precision**, **Recall**, **F1-score**, and **Confusion Matrix** rather than accuracy alone.

---

## 10. Verified Model Evaluation (`n = 2,000` Holdout Test Set)

| Model | 5-Fold CV PR-AUC | Test PR-AUC | Test ROC-AUC | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|
| **Gradient Boosting (Selected)** | **0.8829** | **0.8983** | **0.9730** | **0.9483** | **0.8088** | **0.8730** |
| Random Forest | 0.8849 | 0.8756 | 0.9772 | 0.9062 | 0.8529 | 0.8788 |
| Decision Tree | 0.8415 | 0.8494 | 0.9498 | 0.3425 | 0.9118 | 0.4980 |
| Logistic Regression | 0.4586 | 0.4297 | 0.9385 | 0.1791 | 0.8824 | 0.2978 |

- **Holdout Confusion Matrix (Gradient Boosting, threshold = `0.50`):** `TN = 1,929`, `FP = 3`, `FN = 13`, `TP = 55`.
- **Top 5 Global SHAP Drivers:** `tool_wear_min` (`0.5544`), `rotational_speed_rpm` (`0.5331`), `temp_diff_k` (`0.3798`), `power_w` (`0.2303`), `overstrain_index` (`0.1844`).
- Full report: [reports/model_evaluation.md](reports/model_evaluation.md) | Notebook: [05_predictive_maintenance.ipynb](notebooks/05_predictive_maintenance.ipynb).

---

## 11. Dashboards & Interactive Web Application

- **Streamlit Application (`app/Home.py` + 4 pages):**
  1. Executive Overview
  2. Machine Health
  3. Failure Prediction (live Gradient Boosting inference + SHAP)
  4. Maintenance Planner (adjustable weekly capacity slider)
  5. Business Insights
- **Power BI Desktop Package (`dashboards/`):**
  - 9 Star-Schema CSV exports in `dashboards/powerbi_exports/` (exported directly from MySQL `factoryiq`)
  - 20 clean DAX measures in [dashboards/dax_measures.dax](dashboards/dax_measures.dax)
  - Complete 4-page build blueprint in [dashboards/POWERBI_BUILD_GUIDE.md](dashboards/POWERBI_BUILD_GUIDE.md)
  - *Note:* Add screenshots to `dashboards/screenshots/` after assembling and saving `dashboards/FactoryIQ_Dashboard.pbix` in Power BI Desktop.

---

## 12. Business Recommendations

Summarised from [reports/findings.md](reports/findings.md):
1. **Enforce proactive tool-change alerts at `150–160 min` of tool wear** (AI4I failure rate triples from `2.19%` to `6.80%` past `160 min`).
2. **Monitor engineered physical thresholds (`temp_diff_k`, `power_w`, `overstrain_index`)** rather than raw single-sensor values alone.
3. **Prioritise condition-based inspections on high-criticality Line-B assets (`MCH-06`, `MCH-05`)** to reduce the simulated fleet's `80.89%` corrective maintenance cost share.
4. **Combine dimensional quality audits with maintenance work on Line-B** to tackle defect rate and reliability simultaneously.

---

## 13. Installation & Quickstart

```powershell
# 1. Create and activate Python 3.11 virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 2. Download raw AI4I dataset & run cleaning/feature engineering
python src/data_processing/download_data.py
python -m src.data_processing.clean_ai4i

# 3. Configure local MySQL credentials & load `factoryiq` database
Copy-Item .env.example .env
# Edit .env with your local MySQL username/password
python database/load_data.py

# 4. Run KPI analysis, ML training, decision support, and Power BI exports
python -m src.business_logic.kpis
python -m src.models.train
python -m src.business_logic.decision_support
python dashboards/export_powerbi_tables.py

# 5. Launch Streamlit application
streamlit run app/Home.py

# 6. Run automated test suite
pytest -v
```

---

## 14. Limitations

- **Synthetic Benchmark Data:** AI4I 2020 is synthetic benchmark data, not real plant telemetry; operational tables in `data/simulated/` are explicitly simulated for portfolio demonstration.
- **No Lead-Time Forecasting:** AI4I lacks time-indexed run-to-failure sequences, so the ML model classifies failure-labelled operating states rather than predicting failures hours or days ahead.
- **Probabilistic Risk Layer:** High/Medium risk labels represent elevated statistical probability and never guarantee failure.

---

## 15. Future Improvements

- Integrate real time-series telemetry (e.g., NASA C-MAPSS or live OPC-UA / MQTT streams) to model Remaining Useful Life (RUL) and true advance failure lead times.
- Add probability calibration (Isotonic / Platt scaling) and cost-sensitive threshold tuning tied directly to plant downtime economics.
- Containerise the Streamlit app and ETL pipeline with Docker and automate CI testing via GitHub Actions.

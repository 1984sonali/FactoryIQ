# FactoryIQ — Smart Manufacturing & Predictive Operations Intelligence Platform

> An end-to-end Data Analytics, Business Intelligence, and Predictive Maintenance platform built with Python, MySQL, Scikit-learn, Power BI, and Streamlit.

---

## 1. Project Overview

**FactoryIQ** is a connected manufacturing analytics system designed to help plant managers, reliability engineers, and operations teams monitor equipment health, evaluate production efficiency, understand failure patterns, prioritise maintenance inspections, and control operational costs.

Unlike standalone notebooks or isolated dashboards, FactoryIQ integrates:
- Automated Python data ingestion, validation, and feature engineering
- A relational MySQL database (`factoryiq`) with analytical SQL views
- Exploratory data analysis (EDA) and statistical hypothesis testing
- Predictive maintenance classification models with SHAP explainability
- A business-oriented maintenance risk and inspection prioritisation layer
- Power BI executive and operational dashboards
- An interactive Streamlit decision-support web application

---

## 2. Business Problem

Unplanned equipment downtime, reactive maintenance expenses, and quality defects directly reduce manufacturing throughput and profitability. Operations teams need a unified analytical platform to:
1. Identify high-risk operating conditions associated with machine failure.
2. Quantify production efficiency, defect rates, downtime, and maintenance costs.
3. Prioritise limited maintenance capacity toward the highest-impact machines.

---

## 3. Objectives

- Monitor machine performance and operating sensor conditions.
- Analyse production efficiency, planned vs. actual output, and defect rates.
- Identify machine failure patterns across product types and operating parameters.
- Estimate machine failure probability from operating observations using ML.
- Analyse maintenance expenditure, downtime, and supported reliability KPIs.
- Prioritise machine inspections using risk scoring and operational context.
- Deliver clear, interview-ready business recommendations backed by data.

---

## 4. Dataset Sources

- **Primary Benchmark Dataset:** [AI4I 2020 Predictive Maintenance Dataset](https://archive.ics.uci.edu/dataset/601/ai4i+2020+predictive+maintenance+dataset) (UCI Machine Learning Repository, CC BY 4.0).
  - *Important Note:* The AI4I 2020 dataset is a synthetic benchmark dataset representing realistic industrial milling machine behaviour, not proprietary factory telemetry.
- **Simulated Operational Datasets (Phase 2/3):** Supplementary tables for machine metadata, production records, maintenance logs, downtime events, and quality inspections will be generated with clearly documented assumptions and strictly separated from the original AI4I benchmark data.

---

## 5. Technology Stack

| Layer | Technology |
|---|---|
| Programming | Python 3.11 |
| Data Processing | Pandas, NumPy |
| Visualisation | Matplotlib, Seaborn, Plotly |
| Relational Database | MySQL 8.0, SQLAlchemy, PyMySQL |
| Analysis Notebooks | Jupyter Notebook |
| Statistical Analysis | SciPy, Statsmodels |
| Machine Learning & Explainability | Scikit-learn, SHAP, Joblib |
| Business Intelligence | Power BI Desktop |
| Web Application | Streamlit |
| Testing & Version Control | Pytest, Git, GitHub |

---

## 6. Project Structure

```text
FactoryIQ/
├── data/
│   ├── raw/            # Original untouched benchmark data (gitignored)
│   ├── processed/      # Cleaned and feature-engineered datasets
│   └── simulated/      # Documented simulated factory operational tables
├── database/           # MySQL schema, data loader, analytical queries & views
├── notebooks/          # Step-by-step Jupyter analysis notebooks (01–05)
├── src/
│   ├── data_processing/
│   ├── feature_engineering/
│   ├── models/
│   ├── evaluation/
│   └── business_logic/
├── models/             # Serialised trained ML models
├── dashboards/         # Power BI exports, DAX measures & build guides
├── app/                # Streamlit multi-page application
├── reports/            # Business analysis, model evaluation & findings
├── tests/              # Automated pytest test suite
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

---

## 7. Installation & Setup

```powershell
# 1. Create and activate the Python virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install project dependencies
pip install -r requirements.txt

# 3. Configure local environment variables
Copy-Item .env.example .env
# Edit .env with your local MySQL credentials (never commit .env)
```

---

## 8. Development Roadmap

- [x] **Phase 1:** Environment inspection & repository setup
- [ ] **Phase 2:** Dataset acquisition & data understanding
- [ ] **Phase 3:** Python data cleaning & ETL pipeline
- [ ] **Phase 4:** MySQL database design & integration
- [ ] **Phase 5:** Exploratory & statistical analysis
- [ ] **Phase 6:** Business KPI analysis
- [ ] **Phase 7:** Machine learning & evaluation
- [ ] **Phase 8:** Maintenance decision-support logic
- [ ] **Phase 9:** Power BI dashboards
- [ ] **Phase 10:** Streamlit application
- [ ] **Phase 11:** Testing & final documentation
- [ ] **Phase 12:** GitHub publication

---

## 9. Limitations & Data Transparency

- The AI4I 2020 dataset supports classification of failure-labelled operating observations and does **not** contain time-indexed run-to-failure lead times; therefore, the model does not claim to predict failures hours or days in advance.
- Findings derived from the original AI4I benchmark dataset will always be reported separately from findings derived from simulated operational tables.

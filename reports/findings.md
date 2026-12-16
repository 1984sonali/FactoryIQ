# FactoryIQ — Executive Findings & Operational Recommendations

> **Data Provenance Policy:** Every finding below explicitly distinguishes results from the **AI4I 2020 Synthetic Benchmark Dataset** (`10,000` observations) from results derived from the **SIMULATED 2025 Operational Fleet** (`12` machines across `3` production lines).

---

## 1. Key Findings — AI4I 2020 Benchmark Dataset

1. **Imbalanced Failure Prevalence:** `339` of `10,000` observations (**3.39%**, 95% Wilson CI `[3.05%, 3.76%]`) are failure-labelled.
2. **Tool Wear Inflection Point:** Failure rate remains stable around **2.20%** (`0–80 min`) and **2.19%** (`81–160 min`), then jumps over **3×** to **6.80%** (`>160 min`) ($\chi^2 = 124.02$, $p = 1.18 \times 10^{-27}$).
3. **Product Quality Variant Disparity:** Low-quality (`L`) runs experience **3.92%** failures versus Medium (`M`, **2.77%**) and High (`H`, **2.09%**) ($\chi^2 = 13.75$, $p = 0.0010$).
4. **Non-Linear Physical Failure Regimes:** Engineered physics features — `temp_diff_k` (Cohen's *d* = `-0.621`), `power_w` (*d* = `+0.988`), and `overstrain_index` (*d* = `+1.072`) — strongly separate failed from normal operating observations ($p < 10^{-18}$) and all three rank in the **Top 5 global SHAP drivers**.
5. **Model Selection Matters on Imbalanced Data:** **Gradient Boosting** achieves **0.8983 PR-AUC**, **0.9730 ROC-AUC**, **0.9483 Precision**, and **0.8088 Recall** on the holdout test set (`n = 2,000`), dramatically outperforming linear Logistic Regression (**0.4297 PR-AUC**, **0.1791 Precision**).

---

## 2. Key Findings — SIMULATED 2025 Operational Fleet

1. **Output & Utilisation:** Plant produced `568,339` vs. `631,397` planned units (**90.01% efficiency**) at **84.36% machine utilisation**.
2. **Reliability (Event-Based):** Across `167` unplanned failure events, fleet **MTBF = 253.14 run hrs/failure** and **MTTR = 3.37 hrs/repair** (`563.59` unplanned downtime hrs; `808.97` total downtime hrs).
3. **Reactive Maintenance Cost Burden:** Total maintenance spend was **\$228,419.39**, with **80.89%** (**\$184,774.62**) spent on reactive corrective repairs versus **\$43,644.77** on scheduled preventive maintenance.
4. **Line-B Performance Hotspot:** Older equipment on `Line-B` (`MCH-05`, `MCH-06`, `MCH-08`) drives the plant's highest defect rate, lowest efficiency, and highest maintenance expenditure.
5. **Capacity-Constrained Decision Support:** Weighting ML failure probabilities by asset criticality and financial downtime exposure prioritises high-criticality Line-B mills (`MCH-06` #1) within weekly maintenance capacity (`4` machines/week), capturing the highest avoidable downtime risk per inspection dollar.

---

## 3. Prioritised Business Recommendations

| Priority | Action | Evidence Source | Expected Operational Focus |
|---:|---|---|---|
| **1** | Implement proactive tool-change alerts at `150–160 min` of tool wear | AI4I 2020 Benchmark | Directly addresses the >3× failure spike past `160 min` (`TWF` & `OSF`) |
| **2** | Track composite physical indicators (`temp_diff_k`, `power_w`, `overstrain_index`) on shop-floor monitors | AI4I 2020 + SHAP | Targets top 3 failure modes (`HDF`, `OSF`, `PWF`) |
| **3** | Shift older Line-B assets (`MCH-05`, `MCH-06`, `MCH-07`, `MCH-08`) from reactive to condition-based inspections | Simulated 2025 Fleet | Addresses the 80.89% corrective maintenance cost share |
| **4** | Pair dimensional quality audits with maintenance interventions on Line-B | Simulated 2025 Fleet | Targets the plant's highest defect-rate line simultaneously with reliability work |

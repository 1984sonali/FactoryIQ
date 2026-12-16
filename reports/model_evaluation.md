# FactoryIQ — Predictive Maintenance Model Evaluation Report

## 1. Problem Framing & Methodology

- **Dataset:** Cleaned AI4I 2020 Benchmark Dataset (`data/processed/ai4i_cleaned.csv`, `10,000` observations; `339` failures = `3.39%`).
- **Target Variable:** `machine_failure` (`0` = Normal, `1` = Failure).
- **Input Features (Leakage-Free Only):** `product_type`, `air_temp_k`, `process_temp_k`, `rotational_speed_rpm`, `torque_nm`, `tool_wear_min`, `temp_diff_k`, `power_w`, `overstrain_index`.
- **Excluded Columns (Leakage Prevention):** `udi`, `product_id`, `twf`, `hdf`, `pwf`, `osf`, `rnf`.
- **Validation Strategy:** Stratified 80/20 Train/Test split (`8,000` train / `2,000` holdout test, `random_state=42`) + Stratified 5-Fold Cross-Validation on the training set.
- **Primary Selection Metric:** **PR-AUC (Average Precision)** alongside **F1-score**, **Recall**, **Precision**, and **ROC-AUC** (accuracy is not used as a primary metric due to the 96.61% / 3.39% class imbalance).

> **Important Scope Limitation:** The AI4I 2020 dataset contains independent operating observations rather than time-indexed run-to-failure lead times. Therefore, this model classifies **failure-labelled operating observations** and does **not** claim to predict failures hours or days in advance.

---

## 2. Model Comparison (5-Fold CV & Holdout Test Set, n = 2,000)

| model | cv_pr_auc_mean | cv_roc_auc_mean | test_pr_auc | test_roc_auc | test_precision | test_recall | test_f1 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **Gradient Boosting** | 0.8829 | 0.9794 | 0.8983 | 0.9730 | 0.9483 | 0.8088 | 0.8730 |
| **Random Forest** | 0.8849 | 0.9796 | 0.8756 | 0.9772 | 0.9062 | 0.8529 | 0.8788 |
| **Decision Tree** | 0.8415 | 0.9462 | 0.8494 | 0.9498 | 0.3425 | 0.9118 | 0.4980 |
| **Logistic Regression** | 0.4586 | 0.9233 | 0.4297 | 0.9385 | 0.1791 | 0.8824 | 0.2978 |

---

## 3. Selected Production Model: **Gradient Boosting**

- **Saved Artifact:** `models/failure_prediction_model.joblib`
- **Holdout Test Performance (Threshold = 0.5):**
  - **PR-AUC:** `0.8983`
  - **ROC-AUC:** `0.9730`
  - **Precision:** `0.9483`
  - **Recall:** `0.8088`
  - **F1-Score:** `0.8730`
- **Holdout Confusion Matrix (n = 2,000; 68 actual failures):**
  - True Negatives (`TN`): **1,929**
  - False Positives (`FP`): **3**
  - False Negatives (`FN`): **13**
  - True Positives (`TP`): **55**

---

## 4. Model Explainability (Global SHAP Feature Importance)

Mean absolute SHAP values computed on the holdout test set (`n = 2,000`):

| Rank | Feature | Mean |SHAP| Impact |
|---:|---|---:|
| 1 | `tool_wear_min` | 0.5544 |
| 2 | `rotational_speed_rpm` | 0.5331 |
| 3 | `temp_diff_k` | 0.3798 |
| 4 | `power_w` | 0.2303 |
| 5 | `overstrain_index` | 0.1844 |
| 6 | `torque_nm` | 0.1589 |
| 7 | `process_temp_k` | 0.0681 |
| 8 | `air_temp_k` | 0.0457 |
| 9 | `product_type_L` | 0.0390 |
| 10 | `product_type_H` | 0.0128 |

### Business Interpretation of Top Drivers
- **`tool_wear_min` (#1) and `rotational_speed_rpm` (#2)** lead global SHAP impact, capturing cutting-tool degradation (`TWF`/`OSF`) and abnormal speed regimes.
- **All three engineered physics features (`temp_diff_k` #3, `power_w` #4, `overstrain_index` #5)** rank directly in the top 5 — validating our Phase 3 feature engineering for Heat Dissipation (`HDF`), Power (`PWF`), and Overstrain (`OSF`) failure regimes.

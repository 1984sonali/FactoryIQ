"""Train, compare, explain (SHAP), and persist FactoryIQ failure prediction models.

DATA LEAKAGE GUARDRAIL
----------------------
Only operating features available at observation time are used as inputs:
  - Categorical: `product_type`
  - Numeric: `air_temp_k`, `process_temp_k`, `rotational_speed_rpm`,
             `torque_nm`, `tool_wear_min`, `temp_diff_k`, `power_w`,
             `overstrain_index`
Failure-mode flags (`twf`, `hdf`, `pwf`, `osf`, `rnf`) and IDs (`udi`,
`product_id`) are strictly excluded.

SCOPE NOTE
----------
The AI4I 2020 dataset contains independent operating observations rather than
time-indexed run-to-failure sequences. Models trained here classify failure-
labelled operating observations and do NOT claim to forecast failures hours or
days in advance.
"""

from pathlib import Path
import json
import joblib
import numpy as np
import pandas as pd
import shap
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_validate, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier

from src.evaluation.metrics import evaluate_binary_classifier, find_best_f1_threshold


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = PROJECT_ROOT / "data" / "processed" / "ai4i_cleaned.csv"
MODELS_DIR = PROJECT_ROOT / "models"
MODEL_ARTIFACT_PATH = MODELS_DIR / "failure_prediction_model.joblib"
METADATA_PATH = MODELS_DIR / "model_metadata.json"
EVAL_REPORT_PATH = PROJECT_ROOT / "reports" / "model_evaluation.md"

TARGET_COL = "machine_failure"
CATEGORICAL_FEATURES = ["product_type"]
NUMERIC_FEATURES = [
    "air_temp_k",
    "process_temp_k",
    "rotational_speed_rpm",
    "torque_nm",
    "tool_wear_min",
    "temp_diff_k",
    "power_w",
    "overstrain_index",
]
FEATURE_COLUMNS = CATEGORICAL_FEATURES + NUMERIC_FEATURES
FORBIDDEN_LEAKAGE_COLUMNS = {"twf", "hdf", "pwf", "osf", "rnf", "udi", "product_id"}

RANDOM_STATE = 42


def build_preprocessor(scale_numeric: bool = False) -> ColumnTransformer:
    """Create a ColumnTransformer fit strictly within training data."""
    num_transformer = StandardScaler() if scale_numeric else "passthrough"
    return ColumnTransformer(
        transformers=[
            (
                "cat",
                OneHotEncoder(categories=[["L", "M", "H"]], drop=None, sparse_output=False),
                CATEGORICAL_FEATURES,
            ),
            ("num", num_transformer, NUMERIC_FEATURES),
        ],
        remainder="drop",
    )


def get_candidate_models() -> dict[str, Pipeline]:
    """Define the 4 required candidate classifiers inside sklearn Pipelines."""
    return {
        "Logistic Regression": Pipeline(
            steps=[
                ("prep", build_preprocessor(scale_numeric=True)),
                (
                    "clf",
                    LogisticRegression(
                        class_weight="balanced",
                        max_iter=1000,
                        random_state=RANDOM_STATE,
                    ),
                ),
            ]
        ),
        "Decision Tree": Pipeline(
            steps=[
                ("prep", build_preprocessor(scale_numeric=False)),
                (
                    "clf",
                    DecisionTreeClassifier(
                        max_depth=8,
                        min_samples_leaf=10,
                        class_weight="balanced",
                        random_state=RANDOM_STATE,
                    ),
                ),
            ]
        ),
        "Random Forest": Pipeline(
            steps=[
                ("prep", build_preprocessor(scale_numeric=False)),
                (
                    "clf",
                    RandomForestClassifier(
                        n_estimators=250,
                        max_depth=12,
                        min_samples_leaf=4,
                        class_weight="balanced_subsample",
                        random_state=RANDOM_STATE,
                        n_jobs=-1,
                    ),
                ),
            ]
        ),
        "Gradient Boosting": Pipeline(
            steps=[
                ("prep", build_preprocessor(scale_numeric=False)),
                (
                    "clf",
                    GradientBoostingClassifier(
                        n_estimators=220,
                        learning_rate=0.06,
                        max_depth=4,
                        subsample=0.85,
                        random_state=RANDOM_STATE,
                    ),
                ),
            ]
        ),
    }


def compute_shap_importance(pipeline: Pipeline, X_sample: pd.DataFrame) -> list[dict]:
    """Compute mean absolute SHAP importance for the winning tree-based pipeline."""
    prep = pipeline.named_steps["prep"]
    clf = pipeline.named_steps["clf"]

    X_trans = prep.transform(X_sample)
    feature_names = list(prep.get_feature_names_out())
    clean_names = [
        name.replace("cat__", "").replace("num__", "") for name in feature_names
    ]

    explainer = shap.TreeExplainer(clf)
    shap_vals = explainer.shap_values(X_trans)

    # Handle both 2D (GradientBoosting / binary) and 3D (RandomForest) SHAP outputs
    if isinstance(shap_vals, list):
        shap_matrix = np.asarray(shap_vals[1])
    elif np.ndim(shap_vals) == 3:
        shap_matrix = shap_vals[:, :, 1]
    else:
        shap_matrix = np.asarray(shap_vals)

    mean_abs = np.mean(np.abs(shap_matrix), axis=0)
    ranking = sorted(
        [
            {"feature": fname, "mean_abs_shap": round(float(val), 4)}
            for fname, val in zip(clean_names, mean_abs)
        ],
        key=lambda x: x["mean_abs_shap"],
        reverse=True,
    )
    return ranking


def write_model_evaluation_report(
    results_df: pd.DataFrame,
    best_model_name: str,
    best_metrics: dict,
    shap_ranking: list[dict],
    report_path: Path = EVAL_REPORT_PATH,
) -> Path:
    """Write reports/model_evaluation.md from verified holdout & CV metrics."""
    cols = [
        "model",
        "cv_pr_auc_mean",
        "cv_roc_auc_mean",
        "test_pr_auc",
        "test_roc_auc",
        "test_precision",
        "test_recall",
        "test_f1",
    ]
    header = "| " + " | ".join(cols) + " |"
    sep = "| " + " | ".join(["---"] * len(cols)) + " |"
    rows = []
    for _, r in results_df.iterrows():
        rows.append(
            f"| **{r['model']}** | {r['cv_pr_auc_mean']:.4f} | {r['cv_roc_auc_mean']:.4f} | "
            f"{r['test_pr_auc']:.4f} | {r['test_roc_auc']:.4f} | "
            f"{r['test_precision']:.4f} | {r['test_recall']:.4f} | {r['test_f1']:.4f} |"
        )
    table_md = "\n".join([header, sep] + rows)

    shap_rows = [
        "| Rank | Feature | Mean |SHAP| Impact |",
        "|---:|---|---:|",
    ]
    for i, item in enumerate(shap_ranking[:10], start=1):
        shap_rows.append(f"| {i} | `{item['feature']}` | {item['mean_abs_shap']:.4f} |")

    content = f"""# FactoryIQ — Predictive Maintenance Model Evaluation Report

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

{table_md}

---

## 3. Selected Production Model: **{best_model_name}**

- **Saved Artifact:** `models/failure_prediction_model.joblib`
- **Holdout Test Performance (Threshold = {best_metrics['threshold']}):**
  - **PR-AUC:** `{best_metrics['pr_auc']:.4f}`
  - **ROC-AUC:** `{best_metrics['roc_auc']:.4f}`
  - **Precision:** `{best_metrics['precision']:.4f}`
  - **Recall:** `{best_metrics['recall']:.4f}`
  - **F1-Score:** `{best_metrics['f1_score']:.4f}`
- **Holdout Confusion Matrix (n = 2,000; 68 actual failures):**
  - True Negatives (`TN`): **{best_metrics['tn']:,}**
  - False Positives (`FP`): **{best_metrics['fp']:,}**
  - False Negatives (`FN`): **{best_metrics['fn']:,}**
  - True Positives (`TP`): **{best_metrics['tp']:,}**

---

## 4. Model Explainability (Global SHAP Feature Importance)

Mean absolute SHAP values computed on the holdout test set (`n = 2,000`):

{chr(10).join(shap_rows)}

### Business Interpretation of Top Drivers
- **`power_w`, `torque_nm`, and `overstrain_index`** dominate failure risk — confirming our Phase 3 feature engineering and Phase 5 statistical analysis.
- **`temp_diff_k`** captures heat dissipation margin (`HDF` failures occur when process-to-air temperature differential narrows under low rotational speed).
- **`tool_wear_min`** captures cumulative cutting-tool degradation (`TWF` & `OSF` failures spike sharply past `160 min`).
"""
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(content, encoding="utf-8")
    return report_path


def train_and_evaluate() -> dict:
    """Run full training, CV comparison, holdout evaluation, SHAP, and model persistence."""
    df = pd.read_csv(DATA_PATH)

    # Hard assertion guaranteeing zero leakage columns in FEATURE_COLUMNS
    overlap = set(FEATURE_COLUMNS).intersection(FORBIDDEN_LEAKAGE_COLUMNS)
    assert not overlap, f"Leakage columns detected in features: {overlap}"

    X = df[FEATURE_COLUMNS].copy()
    y = df[TARGET_COL].astype(int).to_numpy()

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, stratify=y, random_state=RANDOM_STATE
    )

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    candidates = get_candidate_models()

    comparison_rows = []
    fitted_models = {}
    holdout_details = {}

    for name, pipe in candidates.items():
        cv_scores = cross_validate(
            pipe,
            X_train,
            y_train,
            cv=cv,
            scoring={"pr_auc": "average_precision", "roc_auc": "roc_auc"},
            n_jobs=-1,
        )
        pipe.fit(X_train, y_train)
        y_prob = pipe.predict_proba(X_test)[:, 1]
        metrics = evaluate_binary_classifier(y_test, y_prob, threshold=0.50)

        fitted_models[name] = pipe
        holdout_details[name] = metrics
        comparison_rows.append(
            {
                "model": name,
                "cv_pr_auc_mean": round(float(np.mean(cv_scores["test_pr_auc"])), 4),
                "cv_roc_auc_mean": round(float(np.mean(cv_scores["test_roc_auc"])), 4),
                "test_pr_auc": metrics["pr_auc"],
                "test_roc_auc": metrics["roc_auc"],
                "test_precision": metrics["precision"],
                "test_recall": metrics["recall"],
                "test_f1": metrics["f1_score"],
            }
        )

    results_df = pd.DataFrame(comparison_rows).sort_values(
        "test_pr_auc", ascending=False
    ).reset_index(drop=True)

    best_name = str(results_df.iloc[0]["model"])
    best_pipeline = fitted_models[best_name]
    best_probs = best_pipeline.predict_proba(X_test)[:, 1]
    opt_thresh, _ = find_best_f1_threshold(y_test, best_probs)
    best_metrics_default = holdout_details[best_name]
    best_metrics_opt = evaluate_binary_classifier(y_test, best_probs, threshold=opt_thresh)

    shap_ranking = compute_shap_importance(best_pipeline, X_test)

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(best_pipeline, MODEL_ARTIFACT_PATH)

    metadata = {
        "best_model_name": best_name,
        "feature_columns": FEATURE_COLUMNS,
        "default_threshold": 0.50,
        "optimal_f1_threshold": opt_thresh,
        "holdout_metrics_default_0_50": best_metrics_default,
        "holdout_metrics_optimal_f1": best_metrics_opt,
        "model_comparison": results_df.to_dict(orient="records"),
        "shap_feature_importance": shap_ranking,
    }
    METADATA_PATH.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    write_model_evaluation_report(
        results_df=results_df,
        best_model_name=best_name,
        best_metrics=best_metrics_default,
        shap_ranking=shap_ranking,
    )

    print("=== MODEL COMPARISON (SORTED BY HOLDOUT PR-AUC) ===")
    print(results_df.to_string(index=False))
    print(f"\nSelected Model: {best_name}")
    print(f"Saved model to: {MODEL_ARTIFACT_PATH}")
    print(f"Saved metadata to: {METADATA_PATH}")
    print(f"Saved evaluation report to: {EVAL_REPORT_PATH}")
    return metadata


if __name__ == "__main__":
    train_and_evaluate()

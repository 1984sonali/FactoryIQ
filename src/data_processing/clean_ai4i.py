"""Clean, validate, and enrich the AI4I 2020 dataset for FactoryIQ.

The raw dataset (`data/raw/ai4i2020.csv`) is never modified in place.
Cleaned output is saved to `data/processed/ai4i_cleaned.csv`, and an automated
data quality report is written to `reports/data_quality_report.md`.
"""

from pathlib import Path
import pandas as pd

from src.feature_engineering.features import add_engineered_features


PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_AI4I_PATH = PROJECT_ROOT / "data" / "raw" / "ai4i2020.csv"
PROCESSED_AI4I_PATH = PROJECT_ROOT / "data" / "processed" / "ai4i_cleaned.csv"
SIMULATED_DIR = PROJECT_ROOT / "data" / "simulated"
QUALITY_REPORT_PATH = PROJECT_ROOT / "reports" / "data_quality_report.md"

COLUMN_RENAME_MAP = {
    "UDI": "udi",
    "Product ID": "product_id",
    "Type": "product_type",
    "Air temperature [K]": "air_temp_k",
    "Process temperature [K]": "process_temp_k",
    "Rotational speed [rpm]": "rotational_speed_rpm",
    "Torque [Nm]": "torque_nm",
    "Tool wear [min]": "tool_wear_min",
    "Machine failure": "machine_failure",
    "TWF": "twf",
    "HDF": "hdf",
    "PWF": "pwf",
    "OSF": "osf",
    "RNF": "rnf",
}

VALID_PRODUCT_TYPES = {"L", "M", "H"}
BINARY_COLUMNS = ["machine_failure", "twf", "hdf", "pwf", "osf", "rnf"]


def load_raw_ai4i(path: Path = RAW_AI4I_PATH) -> pd.DataFrame:
    """Load the raw AI4I 2020 CSV without modifying it."""
    if not path.exists():
        raise FileNotFoundError(
            f"Raw dataset not found at {path}. Run src/data_processing/download_data.py first."
        )
    return pd.read_csv(path)


def standardize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Rename columns to clean snake_case and enforce expected data types."""
    missing_raw = [c for c in COLUMN_RENAME_MAP if c not in df.columns]
    if missing_raw:
        raise ValueError(f"Unexpected schema; missing raw columns: {missing_raw}")

    clean_df = df.rename(columns=COLUMN_RENAME_MAP).copy()
    clean_df["product_id"] = clean_df["product_id"].astype(str).str.strip()
    clean_df["product_type"] = clean_df["product_type"].astype(str).str.strip().str.upper()

    int_cols = ["udi", "rotational_speed_rpm", "tool_wear_min"] + BINARY_COLUMNS
    for col in int_cols:
        clean_df[col] = clean_df[col].astype(int)

    float_cols = ["air_temp_k", "process_temp_k", "torque_nm"]
    for col in float_cols:
        clean_df[col] = clean_df[col].astype(float)

    return clean_df


def validate_ai4i_data(df: pd.DataFrame) -> dict:
    """Run automated data quality and physical range checks on the standardised AI4I table."""
    checks = {
        "row_count": int(len(df)),
        "column_count": int(df.shape[1]),
        "total_missing_values": int(df.isnull().sum().sum()),
        "duplicate_rows": int(df.duplicated().sum()),
        "duplicate_udi": int(df["udi"].duplicated().sum()),
        "duplicate_product_id": int(df["product_id"].duplicated().sum()),
        "invalid_product_types": int((~df["product_type"].isin(VALID_PRODUCT_TYPES)).sum()),
        "invalid_binary_flags": int(
            sum((~df[c].isin([0, 1])).sum() for c in BINARY_COLUMNS)
        ),
        "process_lte_air_temp_count": int((df["process_temp_k"] <= df["air_temp_k"]).sum()),
        "non_positive_rpm_count": int((df["rotational_speed_rpm"] <= 0).sum()),
        "non_positive_torque_count": int((df["torque_nm"] <= 0).sum()),
        "negative_tool_wear_count": int((df["tool_wear_min"] < 0).sum()),
    }

    checks["all_passed"] = all(
        checks[k] == 0
        for k in [
            "total_missing_values",
            "duplicate_rows",
            "duplicate_udi",
            "duplicate_product_id",
            "invalid_product_types",
            "invalid_binary_flags",
            "process_lte_air_temp_count",
            "non_positive_rpm_count",
            "non_positive_torque_count",
            "negative_tool_wear_count",
        ]
    )
    return checks


def validate_simulated_tables(sim_dir: Path = SIMULATED_DIR) -> list[dict]:
    """Validate referential integrity, nulls, and duplicates across simulated CSVs."""
    expected_files = [
        ("machines.csv", "machine_id"),
        ("production_records.csv", "production_id"),
        ("downtime_records.csv", "downtime_id"),
        ("maintenance_records.csv", "maintenance_id"),
        ("quality_inspections.csv", "inspection_id"),
    ]
    results = []
    machines_ids = set(pd.read_csv(sim_dir / "machines.csv")["machine_id"])

    for filename, pk_col in expected_files:
        df = pd.read_csv(sim_dir / filename)
        null_counts = df.isnull().sum()
        # repair_hours is intentionally NULL for Planned Maintenance rows
        unexpected_nulls = int(
            null_counts.drop(labels=["repair_hours"], errors="ignore").sum()
        )
        orphan_machines = (
            int((~df["machine_id"].isin(machines_ids)).sum())
            if "machine_id" in df.columns
            else 0
        )
        results.append(
            {
                "table": filename,
                "rows": int(len(df)),
                "cols": int(df.shape[1]),
                "duplicate_pk": int(df[pk_col].duplicated().sum()),
                "unexpected_nulls": unexpected_nulls,
                "orphan_machine_fk": orphan_machines,
            }
        )
    return results


def write_quality_report(
    ai4i_checks: dict,
    ai4i_df: pd.DataFrame,
    sim_checks: list[dict],
    report_path: Path = QUALITY_REPORT_PATH,
) -> Path:
    """Generate a clean Markdown Data Quality Report in reports/."""
    report_path.parent.mkdir(parents=True, exist_ok=True)

    status_badge = "PASSED" if ai4i_checks["all_passed"] else "ATTENTION REQUIRED"
    failure_rate = ai4i_df["machine_failure"].mean() * 100

    sim_table_lines = [
        "| Table (`data/simulated/`) | Rows | Cols | Duplicate PKs | Unexpected Nulls | Orphan Machine FKs |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for r in sim_checks:
        sim_table_lines.append(
            f"| `{r['table']}` | {r['rows']:,} | {r['cols']} | "
            f"{r['duplicate_pk']} | {r['unexpected_nulls']} | {r['orphan_machine_fk']} |"
        )

    content = f"""# FactoryIQ — Automated Data Quality Report

## 1. AI4I 2020 Benchmark Dataset (`data/processed/ai4i_cleaned.csv`)

- **Overall Validation Status:** **{status_badge}**
- **Source File (untouched):** `data/raw/ai4i2020.csv`
- **Processed Output:** `data/processed/ai4i_cleaned.csv`
- **Dimensions:** `{ai4i_checks['row_count']:,}` rows × `{ai4i_checks['column_count']}` columns (14 standardised + 6 engineered features)
- **Failure Rate (`machine_failure == 1`):** `{int(ai4i_df['machine_failure'].sum())}` / `{len(ai4i_df):,}` (`{failure_rate:.2f}%`)

### Quality & Physical Range Checks

| Check | Count / Result | Status |
|---|---:|---|
| Missing values (all columns) | {ai4i_checks['total_missing_values']} | {'PASS' if ai4i_checks['total_missing_values'] == 0 else 'FAIL'} |
| Exact duplicate rows | {ai4i_checks['duplicate_rows']} | {'PASS' if ai4i_checks['duplicate_rows'] == 0 else 'FAIL'} |
| Duplicate `udi` keys | {ai4i_checks['duplicate_udi']} | {'PASS' if ai4i_checks['duplicate_udi'] == 0 else 'FAIL'} |
| Duplicate `product_id` keys | {ai4i_checks['duplicate_product_id']} | {'PASS' if ai4i_checks['duplicate_product_id'] == 0 else 'FAIL'} |
| Invalid `product_type` values | {ai4i_checks['invalid_product_types']} | {'PASS' if ai4i_checks['invalid_product_types'] == 0 else 'FAIL'} |
| Invalid binary target/mode flags | {ai4i_checks['invalid_binary_flags']} | {'PASS' if ai4i_checks['invalid_binary_flags'] == 0 else 'FAIL'} |
| Rows with `process_temp_k <= air_temp_k` | {ai4i_checks['process_lte_air_temp_count']} | {'PASS' if ai4i_checks['process_lte_air_temp_count'] == 0 else 'FAIL'} |
| Non-positive `rotational_speed_rpm` | {ai4i_checks['non_positive_rpm_count']} | {'PASS' if ai4i_checks['non_positive_rpm_count'] == 0 else 'FAIL'} |
| Non-positive `torque_nm` | {ai4i_checks['non_positive_torque_count']} | {'PASS' if ai4i_checks['non_positive_torque_count'] == 0 else 'FAIL'} |
| Negative `tool_wear_min` | {ai4i_checks['negative_tool_wear_count']} | {'PASS' if ai4i_checks['negative_tool_wear_count'] == 0 else 'FAIL'} |

### Engineered Features Added (Leakage-Free Operating Features Only)
- `temp_diff_k`: `process_temp_k - air_temp_k` (range: `{ai4i_df['temp_diff_k'].min():.2f}` to `{ai4i_df['temp_diff_k'].max():.2f} K`)
- `air_temp_c`: Ambient air temperature in °C (`{ai4i_df['air_temp_c'].min():.2f}` to `{ai4i_df['air_temp_c'].max():.2f} °C`)
- `process_temp_c`: Process temperature in °C (`{ai4i_df['process_temp_c'].min():.2f}` to `{ai4i_df['process_temp_c'].max():.2f} °C`)
- `power_w`: Mechanical power in Watts (`{ai4i_df['power_w'].min():.2f}` to `{ai4i_df['power_w'].max():.2f} W`)
- `overstrain_index`: `torque_nm * tool_wear_min` (`{ai4i_df['overstrain_index'].min():.2f}` to `{ai4i_df['overstrain_index'].max():.2f} Nm·min`)
- `wear_stage`: Categorical tool wear stage (`Low`, `Moderate`, `High`)

---

## 2. Simulated Factory Operational Tables (`data/simulated/`)

*Note: `repair_hours` in `downtime_records.csv` is intentionally `NULL` for `Planned Maintenance` events and populated for `Unplanned Failure` events.*

{chr(10).join(sim_table_lines)}
"""
    report_path.write_text(content, encoding="utf-8")
    return report_path


def run_etl_pipeline() -> pd.DataFrame:
    """Execute the full Phase 3 cleaning, validation, and feature engineering pipeline."""
    raw_df = load_raw_ai4i()
    std_df = standardize_columns(raw_df)
    enriched_df = add_engineered_features(std_df)

    ai4i_checks = validate_ai4i_data(enriched_df)
    if not ai4i_checks["all_passed"]:
        raise RuntimeError(f"AI4I data validation failed: {ai4i_checks}")

    PROCESSED_AI4I_PATH.parent.mkdir(parents=True, exist_ok=True)
    enriched_df.to_csv(PROCESSED_AI4I_PATH, index=False)

    sim_checks = validate_simulated_tables()
    write_quality_report(ai4i_checks, enriched_df, sim_checks)

    print(f"Saved cleaned dataset: {PROCESSED_AI4I_PATH} ({len(enriched_df):,} rows x {enriched_df.shape[1]} cols)")
    print(f"Generated quality report: {QUALITY_REPORT_PATH}")
    return enriched_df


if __name__ == "__main__":
    run_etl_pipeline()

"""Tests for data loading, cleaning, validation, and feature engineering."""

import math
import pandas as pd
import pytest

from src.data_processing.clean_ai4i import (
    load_raw_ai4i,
    standardize_columns,
    validate_ai4i_data,
    validate_simulated_tables,
)
from src.feature_engineering.features import add_engineered_features


def test_load_raw_ai4i_shape_and_columns():
    df = load_raw_ai4i()
    assert df.shape == (10000, 14)
    assert "Machine failure" in df.columns
    assert "Air temperature [K]" in df.columns


def test_standardize_and_validate_ai4i():
    raw = load_raw_ai4i()
    std = standardize_columns(raw)
    enriched = add_engineered_features(std)
    checks = validate_ai4i_data(enriched)

    assert checks["all_passed"] is True
    assert checks["row_count"] == 10000
    assert checks["total_missing_values"] == 0
    assert checks["duplicate_rows"] == 0


def test_feature_engineering_physics_formulas():
    sample = pd.DataFrame(
        [
            {
                "air_temp_k": 300.0,
                "process_temp_k": 310.0,
                "rotational_speed_rpm": 1500,
                "torque_nm": 40.0,
                "tool_wear_min": 100,
            }
        ]
    )
    out = add_engineered_features(sample)
    assert out["temp_diff_k"].iloc[0] == pytest.approx(10.0, abs=1e-4)
    assert out["air_temp_c"].iloc[0] == pytest.approx(26.85, abs=1e-2)
    expected_power = 40.0 * (1500 * 2.0 * math.pi / 60.0)
    assert out["power_w"].iloc[0] == pytest.approx(expected_power, abs=0.05)
    assert out["overstrain_index"].iloc[0] == pytest.approx(4000.0, abs=1e-2)
    assert out["wear_stage"].iloc[0] == "Moderate (81-160m)"


def test_simulated_tables_integrity():
    results = validate_simulated_tables()
    assert len(results) == 5
    for row in results:
        assert row["duplicate_pk"] == 0, f"Duplicate PK in {row['table']}"
        assert row["unexpected_nulls"] == 0, f"Unexpected nulls in {row['table']}"
        assert row["orphan_machine_fk"] == 0, f"Orphan FK in {row['table']}"

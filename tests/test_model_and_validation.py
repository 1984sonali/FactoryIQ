"""Tests for ML model inference, leakage guardrails, and input validation."""

import pandas as pd
import pytest

from src.models.predict import (
    load_model_and_metadata,
    predict_batch,
    predict_single_observation,
    validate_sensor_input,
)
from src.models.train import FEATURE_COLUMNS, FORBIDDEN_LEAKAGE_COLUMNS


def test_no_leakage_columns_in_model_features():
    overlap = set(FEATURE_COLUMNS).intersection(FORBIDDEN_LEAKAGE_COLUMNS)
    assert not overlap, f"Leakage columns found: {overlap}"


def test_single_observation_prediction_nominal_vs_high_stress():
    model, metadata = load_model_and_metadata()
    assert metadata["best_model_name"] in {
        "Gradient Boosting",
        "Random Forest",
        "Decision Tree",
        "Logistic Regression",
    }

    nominal = predict_single_observation(
        product_type="M",
        air_temp_k=299.5,
        process_temp_k=310.2,
        rotational_speed_rpm=1520,
        torque_nm=38.0,
        tool_wear_min=75,
        model=model,
    )
    stress = predict_single_observation(
        product_type="L",
        air_temp_k=303.2,
        process_temp_k=311.0,
        rotational_speed_rpm=1280,
        torque_nm=64.0,
        tool_wear_min=215,
        model=model,
    )

    assert 0.0 <= nominal["failure_probability"] <= 1.0
    assert 0.0 <= stress["failure_probability"] <= 1.0
    assert stress["failure_probability"] > nominal["failure_probability"]
    assert nominal["predicted_failure"] == 0
    assert stress["predicted_failure"] == 1


def test_batch_prediction_returns_valid_probabilities():
    model, _ = load_model_and_metadata()
    sample = pd.read_csv("data/processed/ai4i_cleaned.csv").head(25)
    probs = predict_batch(sample, model=model)
    assert len(probs) == 25
    assert (probs >= 0.0).all() and (probs <= 1.0).all()


def test_input_validation_rejects_bad_inputs():
    with pytest.raises(ValueError):
        validate_sensor_input("X", 300.0, 310.0, 1500, 40.0, 100)

    with pytest.raises(ValueError):
        validate_sensor_input("L", 312.0, 310.0, 1500, 40.0, 100)

    with pytest.raises(ValueError):
        validate_sensor_input("M", 300.0, 310.0, -100, 40.0, 100)

    with pytest.raises(ValueError):
        validate_sensor_input("H", 300.0, 310.0, 1500, 0.0, 100)

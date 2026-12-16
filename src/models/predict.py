"""Reusable inference and input-validation functions for FactoryIQ.

Used by Phase 8 (Maintenance Decision Support), Phase 10 (Streamlit App),
and Phase 11 (Pytest automated test suite).
"""

from pathlib import Path
import json
import joblib
import pandas as pd

from src.feature_engineering.features import add_engineered_features


PROJECT_ROOT = Path(__file__).resolve().parents[2]
MODEL_ARTIFACT_PATH = PROJECT_ROOT / "models" / "failure_prediction_model.joblib"
METADATA_PATH = PROJECT_ROOT / "models" / "model_metadata.json"

FEATURE_COLUMNS = [
    "product_type",
    "air_temp_k",
    "process_temp_k",
    "rotational_speed_rpm",
    "torque_nm",
    "tool_wear_min",
    "temp_diff_k",
    "power_w",
    "overstrain_index",
]

VALID_PRODUCT_TYPES = {"L", "M", "H"}


def load_model_and_metadata(
    model_path: Path = MODEL_ARTIFACT_PATH,
    metadata_path: Path = METADATA_PATH,
) -> tuple:
    """Load the serialised sklearn pipeline and its JSON metadata."""
    if not model_path.exists():
        raise FileNotFoundError(
            f"Trained model not found at {model_path}. Run `python -m src.models.train` first."
        )
    model = joblib.load(model_path)
    metadata = json.loads(metadata_path.read_text(encoding="utf-8")) if metadata_path.exists() else {}
    return model, metadata


def validate_sensor_input(
    product_type: str,
    air_temp_k: float,
    process_temp_k: float,
    rotational_speed_rpm: float,
    torque_nm: float,
    tool_wear_min: float,
) -> dict:
    """Validate single-observation operating inputs and return a clean dict."""
    pt = str(product_type).strip().upper()
    if pt not in VALID_PRODUCT_TYPES:
        raise ValueError(f"product_type must be one of {sorted(VALID_PRODUCT_TYPES)}, got '{product_type}'.")
    if not (280.0 <= float(air_temp_k) <= 330.0):
        raise ValueError(f"air_temp_k ({air_temp_k}) is outside valid range [280, 330] K.")
    if not (290.0 <= float(process_temp_k) <= 350.0):
        raise ValueError(f"process_temp_k ({process_temp_k}) is outside valid range [290, 350] K.")
    if float(process_temp_k) <= float(air_temp_k):
        raise ValueError("process_temp_k must be strictly greater than air_temp_k.")
    if not (500.0 <= float(rotational_speed_rpm) <= 4000.0):
        raise ValueError(f"rotational_speed_rpm ({rotational_speed_rpm}) is outside valid range [500, 4000].")
    if not (1.0 <= float(torque_nm) <= 120.0):
        raise ValueError(f"torque_nm ({torque_nm}) is outside valid range [1, 120] Nm.")
    if not (0.0 <= float(tool_wear_min) <= 400.0):
        raise ValueError(f"tool_wear_min ({tool_wear_min}) is outside valid range [0, 400] min.")

    return {
        "product_type": pt,
        "air_temp_k": float(air_temp_k),
        "process_temp_k": float(process_temp_k),
        "rotational_speed_rpm": float(rotational_speed_rpm),
        "torque_nm": float(torque_nm),
        "tool_wear_min": float(tool_wear_min),
    }


def predict_single_observation(
    product_type: str,
    air_temp_k: float,
    process_temp_k: float,
    rotational_speed_rpm: float,
    torque_nm: float,
    tool_wear_min: float,
    model=None,
) -> dict:
    """Validate inputs, engineer features, and return failure probability & drivers."""
    clean_input = validate_sensor_input(
        product_type=product_type,
        air_temp_k=air_temp_k,
        process_temp_k=process_temp_k,
        rotational_speed_rpm=rotational_speed_rpm,
        torque_nm=torque_nm,
        tool_wear_min=tool_wear_min,
    )
    row_df = pd.DataFrame([clean_input])
    enriched_df = add_engineered_features(row_df)

    if model is None:
        model, _ = load_model_and_metadata()

    prob = float(model.predict_proba(enriched_df[FEATURE_COLUMNS])[0, 1])

    # Identify plain-language operating warnings for transparency
    drivers = []
    if float(enriched_df["temp_diff_k"].iloc[0]) < 8.6 and clean_input["rotational_speed_rpm"] < 1380:
        drivers.append("Narrow temperature margin (<8.6 K) at low RPM — elevated heat dissipation risk.")
    if float(enriched_df["power_w"].iloc[0]) < 3500 or float(enriched_df["power_w"].iloc[0]) > 9000:
        drivers.append(f"Mechanical power ({enriched_df['power_w'].iloc[0]:.0f} W) is outside normal operating band (3,500–9,000 W).")
    if float(enriched_df["overstrain_index"].iloc[0]) > 10500:
        drivers.append(f"High overstrain index ({enriched_df['overstrain_index'].iloc[0]:,.0f} Nm·min) from combined torque and tool wear.")
    if clean_input["tool_wear_min"] > 180:
        drivers.append(f"Tool wear ({clean_input['tool_wear_min']:.0f} min) is in the high-wear zone (>180 min).")
    if not drivers:
        drivers.append("Operating parameters are within typical nominal ranges.")

    return {
        "failure_probability": round(prob, 4),
        "predicted_failure": int(prob >= 0.50),
        "engineered_features": {
            "temp_diff_k": float(enriched_df["temp_diff_k"].iloc[0]),
            "power_w": float(enriched_df["power_w"].iloc[0]),
            "overstrain_index": float(enriched_df["overstrain_index"].iloc[0]),
            "wear_stage": str(enriched_df["wear_stage"].iloc[0]),
        },
        "operating_signals": drivers,
    }


def predict_batch(df: pd.DataFrame, model=None) -> pd.Series:
    """Predict failure probabilities for a cleaned DataFrame."""
    if model is None:
        model, _ = load_model_and_metadata()
    enriched = add_engineered_features(df) if "power_w" not in df.columns else df
    probs = model.predict_proba(enriched[FEATURE_COLUMNS])[:, 1]
    return pd.Series(probs, index=df.index, name="failure_probability")

"""Reusable domain-driven feature engineering for FactoryIQ.

All features engineered here depend ONLY on operating inputs available at
prediction time (temperatures, rotational speed, torque, tool wear, product type).
Failure-mode flags (twf, hdf, pwf, osf, rnf) are NEVER used as inputs.
"""

import numpy as np
import pandas as pd


REQUIRED_OPERATING_COLUMNS = [
    "air_temp_k",
    "process_temp_k",
    "rotational_speed_rpm",
    "torque_nm",
    "tool_wear_min",
]


def add_engineered_features(df: pd.DataFrame) -> pd.DataFrame:
    """Add physically meaningful manufacturing features to a standardised dataframe.

    Works identically for full batch datasets (ETL/training) and single-row
    DataFrames (Streamlit live inference).
    """
    missing = [c for c in REQUIRED_OPERATING_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required operating columns for feature engineering: {missing}")

    out = df.copy()

    # 1. Temperature differential (Kelvin / Celsius delta) -> key signal for Heat Dissipation Failure (HDF)
    out["temp_diff_k"] = (out["process_temp_k"] - out["air_temp_k"]).round(4)

    # 2. Human-readable Celsius equivalents for business reporting & dashboards
    out["air_temp_c"] = (out["air_temp_k"] - 273.15).round(2)
    out["process_temp_c"] = (out["process_temp_k"] - 273.15).round(2)

    # 3. Mechanical power in Watts: P = Torque (Nm) * Angular Velocity (rad/s)
    #    where omega = rpm * 2 * pi / 60 -> key signal for Power Failure (PWF)
    angular_velocity_rad_s = out["rotational_speed_rpm"] * (2.0 * np.pi / 60.0)
    out["power_w"] = (out["torque_nm"] * angular_velocity_rad_s).round(2)

    # 4. Overstrain index: Torque * Tool Wear -> key signal for Overstrain Failure (OSF)
    out["overstrain_index"] = (out["torque_nm"] * out["tool_wear_min"]).round(2)

    # 5. Tool wear stage (categorical band for EDA & business summaries)
    out["wear_stage"] = pd.cut(
        out["tool_wear_min"],
        bins=[-1, 80, 160, 1000],
        labels=["Low (0-80m)", "Moderate (81-160m)", "High (>160m)"],
    ).astype(str)

    return out

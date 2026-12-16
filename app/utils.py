"""Shared cached data & model loaders for the FactoryIQ Streamlit application."""

import sys
from pathlib import Path
import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.business_logic.kpis import (
    AI4I_CLEANED_PATH,
    compute_ai4i_kpis,
    compute_fleet_kpis,
    compute_line_kpis,
    compute_machine_kpis,
    load_operational_datasets,
)
from src.models.predict import load_model_and_metadata


@st.cache_data
def get_ai4i_data() -> pd.DataFrame:
    return pd.read_csv(AI4I_CLEANED_PATH)


@st.cache_data
def get_operational_bundle() -> dict:
    ops = load_operational_datasets()
    machine_kpis = compute_machine_kpis(ops)
    fleet_kpis = compute_fleet_kpis(ops)
    line_kpis = compute_line_kpis(machine_kpis)
    return {
        "ops": ops,
        "machine_kpis": machine_kpis,
        "fleet_kpis": fleet_kpis,
        "line_kpis": line_kpis,
    }


@st.cache_data
def get_ai4i_summary() -> dict:
    return compute_ai4i_kpis(get_ai4i_data())


@st.cache_resource
def get_trained_model_bundle() -> tuple:
    return load_model_and_metadata()

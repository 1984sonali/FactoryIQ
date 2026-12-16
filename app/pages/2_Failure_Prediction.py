"""Page 2 — Interactive Failure Prediction & SHAP Explainability."""

import sys
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

APP_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = APP_DIR.parent
for p in (str(APP_DIR), str(PROJECT_ROOT)):
    if p not in sys.path:
        sys.path.insert(0, p)

from src.business_logic.decision_support import recommend_action_for_observation
from src.models.predict import predict_single_observation
from utils import get_trained_model_bundle


st.set_page_config(page_title="FactoryIQ — Failure Prediction", page_icon="🤖", layout="wide")
st.title("🤖 Machine Failure Probability Predictor")
st.caption(
    "Uses the trained **Gradient Boosting** model (Holdout PR-AUC: `0.8983`, ROC-AUC: `0.9730`) "
    "to classify failure-labelled operating states. *Note: Does not claim multi-hour advance forecasting.*"
)

model, metadata = get_trained_model_bundle()

# Quick scenario presets for easy live demos
PRESETS = {
    "Custom Input": None,
    "Nominal Operating State (Low Risk)": {
        "product_type": "M", "air_temp_k": 299.5, "process_temp_k": 310.2,
        "rotational_speed_rpm": 1520, "torque_nm": 38.0, "tool_wear_min": 75,
        "criticality": "Medium",
    },
    "Heat Dissipation Stress (Low RPM + Narrow Temp Gap)": {
        "product_type": "L", "air_temp_k": 302.8, "process_temp_k": 310.8,
        "rotational_speed_rpm": 1310, "torque_nm": 52.0, "tool_wear_min": 145,
        "criticality": "High",
    },
    "Severe Overstrain & High Tool Wear (High Risk)": {
        "product_type": "L", "air_temp_k": 301.2, "process_temp_k": 310.6,
        "rotational_speed_rpm": 1340, "torque_nm": 63.5, "tool_wear_min": 218,
        "criticality": "High",
    },
}

preset_choice = st.selectbox("Load Example Operating Scenario (Optional)", list(PRESETS.keys()))
preset = PRESETS[preset_choice]

col_in, col_out = st.columns([1.05, 1.25])

with col_in:
    st.subheader("Enter Operating Sensor Readings")
    with st.form("prediction_form"):
        p_types = ["L", "M", "H"]
        default_pt = p_types.index(preset["product_type"]) if preset else 1
        product_type = st.selectbox("Product Quality Type", p_types, index=default_pt)

        air_temp_k = st.slider(
            "Air Temperature [K]", 295.0, 305.0,
            float(preset["air_temp_k"]) if preset else 300.0, 0.1
        )
        process_temp_k = st.slider(
            "Process Temperature [K]", 305.0, 315.0,
            float(preset["process_temp_k"]) if preset else 310.0, 0.1
        )
        rotational_speed_rpm = st.slider(
            "Rotational Speed [rpm]", 1150, 2900,
            int(preset["rotational_speed_rpm"]) if preset else 1500, 10
        )
        torque_nm = st.slider(
            "Torque [Nm]", 4.0, 77.0,
            float(preset["torque_nm"]) if preset else 40.0, 0.5
        )
        tool_wear_min = st.slider(
            "Tool Wear [min]", 0, 255,
            int(preset["tool_wear_min"]) if preset else 105, 1
        )

        st.markdown("**Operational Context (for Maintenance Decision Layer)**")
        crits = ["High", "Medium", "Low"]
        default_crit = crits.index(preset["criticality"]) if preset else 0
        criticality = st.selectbox("Machine Criticality", crits, index=default_crit)
        hourly_dt_cost = st.number_input("Hourly Downtime Cost (USD)", 300.0, 2500.0, 950.0, 50.0)
        inspection_cost = st.number_input("Inspection Cost (USD)", 50.0, 600.0, 220.0, 10.0)

        submitted = st.form_submit_button("Run Failure Risk Assessment", type="primary")

with col_out:
    st.subheader("Prediction & Maintenance Decision")
    if process_temp_k <= air_temp_k:
        st.error("Process Temperature must be strictly greater than Air Temperature.")
    else:
        pred = predict_single_observation(
            product_type=product_type,
            air_temp_k=air_temp_k,
            process_temp_k=process_temp_k,
            rotational_speed_rpm=rotational_speed_rpm,
            torque_nm=torque_nm,
            tool_wear_min=tool_wear_min,
            model=model,
        )
        decision = recommend_action_for_observation(
            probability=pred["failure_probability"],
            criticality=criticality,
            hourly_downtime_cost_usd=hourly_dt_cost,
            inspection_cost_usd=inspection_cost,
        )

        m1, m2, m3 = st.columns(3)
        m1.metric("Failure Probability", f"{pred['failure_probability'] * 100:.2f}%")
        m2.metric("Risk Tier", decision["risk_tier"])
        m3.metric("Priority Score", f"{decision['priority_score']} / 100")

        if decision["risk_tier"] == "High Risk":
            st.error(f"**{decision['recommended_action']}** — {decision['explanation']}")
        elif decision["risk_tier"] == "Medium Risk":
            st.warning(f"**{decision['recommended_action']}** — {decision['explanation']}")
        else:
            st.success(f"**{decision['recommended_action']}** — {decision['explanation']}")

        st.markdown("#### Engineered Physical Indicators")
        ef = pred["engineered_features"]
        e1, e2, e3, e4 = st.columns(4)
        e1.metric("Temp Diff", f"{ef['temp_diff_k']:.2f} K")
        e2.metric("Power", f"{ef['power_w']:,.0f} W")
        e3.metric("Overstrain", f"{ef['overstrain_index']:,.0f}")
        e4.metric("Wear Stage", ef["wear_stage"])

        st.markdown("#### Key Operating Signals")
        for sig in pred["operating_signals"]:
            st.write(f"- {sig}")

        st.markdown("#### Expected Financial Exposure")
        f1, f2 = st.columns(2)
        f1.metric("Expected Risk Exposure", f"${decision['expected_risk_exposure_usd']:,.2f}")
        f2.metric("Net Inspection Value", f"${decision['net_inspection_value_usd']:,.2f}")

st.divider()
st.subheader("Global Model Explainability — Top SHAP Feature Importances")
shap_df = pd.DataFrame(metadata.get("shap_feature_importance", [])).head(10)
if not shap_df.empty:
    fig_shap = px.bar(
        shap_df.iloc[::-1],
        x="mean_abs_shap",
        y="feature",
        orientation="h",
        color="mean_abs_shap",
        color_continuous_scale="Blues",
        labels={"mean_abs_shap": "Mean |SHAP Value| (Holdout Set)", "feature": "Feature"},
        height=360,
    )
    fig_shap.update_layout(coloraxis_showscale=False)
    st.plotly_chart(fig_shap, width="stretch")

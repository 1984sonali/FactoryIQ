"""Page 3 — Maintenance Planner & Capacity-Aware Inspection Prioritisation."""

import sys
from pathlib import Path
import plotly.express as px
import streamlit as st

APP_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = APP_DIR.parent
for p in (str(APP_DIR), str(PROJECT_ROOT)):
    if p not in sys.path:
        sys.path.insert(0, p)

from src.business_logic.decision_support import build_fleet_inspection_priority_list
from utils import get_operational_bundle


st.set_page_config(page_title="FactoryIQ — Maintenance Planner", page_icon="🔧", layout="wide")
st.title("🔧 Maintenance Planner & Inspection Priority")
st.caption(
    "Combines trained ML risk scores with **SIMULATED** machine criticality, MTTR, hourly downtime cost, "
    "inspection cost, and weekly team capacity. *High risk indicates elevated probability, not certainty.*"
)

weekly_cap = st.sidebar.slider(
    "Weekly Inspection Capacity (Machines / Week)",
    min_value=1,
    max_value=8,
    value=4,
    step=1,
)

priority_df = build_fleet_inspection_priority_list(weekly_capacity=weekly_cap, save_csv=False)
bundle = get_operational_bundle()
ops = bundle["ops"]

high_cnt = int((priority_df["risk_tier"] == "High Risk").sum())
med_cnt = int((priority_df["risk_tier"] == "Medium Risk").sum())
sched_cnt = int((priority_df["capacity_schedule_slot"] == "Schedule This Week (Within Capacity)").sum())
tot_exposure = float(
    priority_df.loc[
        priority_df["capacity_schedule_slot"] == "Schedule This Week (Within Capacity)",
        "expected_risk_exposure_usd",
    ].sum()
)

c1, c2, c3, c4 = st.columns(4)
c1.metric("High Risk Machines", high_cnt)
c2.metric("Medium Risk Machines", med_cnt)
c3.metric("Scheduled This Week", f"{sched_cnt} / {weekly_cap}")
c4.metric("Scheduled Exposure Covered", f"${tot_exposure:,.0f}")

st.divider()
st.subheader("Prioritised Machine Inspection Schedule")
display_cols = [
    "inspection_rank",
    "machine_id",
    "machine_name",
    "production_line",
    "criticality",
    "predicted_failure_prob",
    "risk_tier",
    "priority_score",
    "expected_risk_exposure_usd",
    "inspection_cost_usd",
    "capacity_schedule_slot",
    "sensor_drivers",
]
st.dataframe(priority_df[display_cols], width="stretch", hide_index=True)

col1, col2 = st.columns(2)
with col1:
    st.subheader("Expected Risk Exposure vs. Priority Score")
    fig_exp = px.bar(
        priority_df.head(8),
        x="machine_id",
        y="expected_risk_exposure_usd",
        color="risk_tier",
        color_discrete_map={
            "High Risk": "#d62828",
            "Medium Risk": "#f4a261",
            "Low Risk": "#2a9d8f",
        },
        hover_data=["machine_name", "criticality", "predicted_failure_prob", "sensor_drivers"],
        labels={"machine_id": "Machine ID", "expected_risk_exposure_usd": "Expected Downtime Exposure (USD)"},
        height=370,
    )
    st.plotly_chart(fig_exp, width="stretch")

with col2:
    st.subheader("Unplanned Downtime Hours by Failure Reason (SIMULATED 2025)")
    unplanned = ops["downtime"][ops["downtime"]["downtime_category"] == "Unplanned Failure"]
    reason_df = (
        unplanned.groupby("failure_reason", as_index=False)
        .agg(hours_lost=("downtime_hours", "sum"), events=("downtime_id", "count"))
        .sort_values("hours_lost", ascending=True)
    )
    fig_reason = px.bar(
        reason_df,
        x="hours_lost",
        y="failure_reason",
        orientation="h",
        text="events",
        color_discrete_sequence=["#457b9d"],
        labels={"hours_lost": "Unplanned Downtime (Hours)", "failure_reason": "Failure Reason"},
        height=370,
    )
    fig_reason.update_traces(texttemplate="%{text} events", textposition="outside")
    st.plotly_chart(fig_reason, width="stretch")

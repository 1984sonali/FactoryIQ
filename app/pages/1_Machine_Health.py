"""Page 1 — Machine Health (AI4I 2020 Sensor Behaviour & Simulated Fleet Reliability)."""

import sys
from pathlib import Path
import plotly.express as px
import streamlit as st

APP_DIR = Path(__file__).resolve().parents[1]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from utils import get_ai4i_data, get_operational_bundle


st.set_page_config(page_title="FactoryIQ — Machine Health", page_icon="⚙️", layout="wide")
st.title("⚙️ Machine Health & Operating Regimes")
st.caption(
    "Explore failure-linked operating conditions in the **AI4I 2020 Benchmark Dataset** "
    "alongside **SIMULATED** fleet reliability metrics."
)

ai4i_df = get_ai4i_data()
bundle = get_operational_bundle()
machine_df = bundle["machine_kpis"]

# Sidebar filters for AI4I
st.sidebar.header("AI4I Benchmark Filters")
product_types = st.sidebar.multiselect(
    "Product Quality Type",
    options=["L", "M", "H"],
    default=["L", "M", "H"],
)
wear_stages = st.sidebar.multiselect(
    "Tool Wear Stage",
    options=["Low (0-80m)", "Moderate (81-160m)", "High (>160m)"],
    default=["Low (0-80m)", "Moderate (81-160m)", "High (>160m)"],
)

filtered_ai4i = ai4i_df[
    ai4i_df["product_type"].isin(product_types)
    & ai4i_df["wear_stage"].isin(wear_stages)
].copy()

if filtered_ai4i.empty:
    st.warning("No AI4I observations match your current filters.")
    st.stop()

filtered_ai4i["Status"] = filtered_ai4i["machine_failure"].map({0: "Normal", 1: "Failure"})

c1, c2, c3, c4 = st.columns(4)
c1.metric("AI4I Observations", f"{len(filtered_ai4i):,}")
c2.metric("Failure Count", f"{int(filtered_ai4i['machine_failure'].sum()):,}")
c3.metric("Failure Rate", f"{filtered_ai4i['machine_failure'].mean() * 100:.2f}%")
c4.metric("Avg Mechanical Power", f"{filtered_ai4i['power_w'].mean():,.0f} W")

st.divider()

col1, col2 = st.columns(2)
with col1:
    st.subheader("Failure Rate by Product Type & Wear Stage (AI4I)")
    grp = (
        filtered_ai4i.groupby(["product_type", "wear_stage"], as_index=False)["machine_failure"]
        .mean()
    )
    grp["failure_rate_pct"] = (grp["machine_failure"] * 100).round(2)
    fig_bar = px.bar(
        grp,
        x="wear_stage",
        y="failure_rate_pct",
        color="product_type",
        barmode="group",
        category_orders={"wear_stage": ["Low (0-80m)", "Moderate (81-160m)", "High (>160m)"]},
        color_discrete_map={"L": "#e76f51", "M": "#f4a261", "H": "#2a9d8f"},
        labels={"wear_stage": "Tool Wear Stage", "failure_rate_pct": "Failure Rate (%)", "product_type": "Type"},
        height=390,
    )
    st.plotly_chart(fig_bar, width="stretch")

with col2:
    st.subheader("Torque vs. Rotational Speed Failure Regimes (AI4I)")
    # Plot all failures + a clean random sample of normal points for responsive rendering
    failures_only = filtered_ai4i[filtered_ai4i["machine_failure"] == 1]
    normals_only = filtered_ai4i[filtered_ai4i["machine_failure"] == 0]
    if len(normals_only) > 2000:
        normals_only = normals_only.sample(2000, random_state=42)
    plot_df = normals_only._append(failures_only) if hasattr(normals_only, "_append") else normals_only
    import pandas as pd
    plot_df = pd.concat([normals_only, failures_only], ignore_index=True)

    fig_scatter = px.scatter(
        plot_df,
        x="rotational_speed_rpm",
        y="torque_nm",
        color="Status",
        color_discrete_map={"Normal": "#2a9d8f", "Failure": "#d62828"},
        opacity=0.65,
        hover_data=["product_type", "temp_diff_k", "tool_wear_min", "power_w"],
        labels={"rotational_speed_rpm": "Rotational Speed [rpm]", "torque_nm": "Torque [Nm]"},
        height=390,
    )
    st.plotly_chart(fig_scatter, width="stretch")

st.subheader("Temperature Differential & Overstrain Comparison (AI4I)")
col3, col4 = st.columns(2)
with col3:
    fig_td = px.box(
        filtered_ai4i,
        x="Status",
        y="temp_diff_k",
        color="Status",
        color_discrete_map={"Normal": "#2a9d8f", "Failure": "#e76f51"},
        labels={"temp_diff_k": "Process - Air Temp [K]"},
        height=340,
    )
    fig_td.update_layout(showlegend=False)
    st.plotly_chart(fig_td, width="stretch")

with col4:
    fig_os = px.box(
        filtered_ai4i,
        x="Status",
        y="overstrain_index",
        color="Status",
        color_discrete_map={"Normal": "#2a9d8f", "Failure": "#e76f51"},
        labels={"overstrain_index": "Overstrain Index (Torque × Wear)"},
        height=340,
    )
    fig_os.update_layout(showlegend=False)
    st.plotly_chart(fig_os, width="stretch")

st.divider()
st.subheader("Machine-Level Unplanned Failures & MTBF (SIMULATED 2025 Fleet)")
fig_fleet = px.bar(
    machine_df.sort_values("unplanned_failure_count", ascending=False),
    x="machine_name",
    y="unplanned_failure_count",
    color="criticality",
    color_discrete_map={"High": "#e76f51", "Medium": "#f4a261", "Low": "#2a9d8f"},
    hover_data=["production_line", "mtbf_hours", "mttr_hours", "total_downtime_cost_usd"],
    labels={"machine_name": "Machine", "unplanned_failure_count": "Unplanned Failures (2025)"},
    height=360,
)
st.plotly_chart(fig_fleet, width="stretch")

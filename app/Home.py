"""FactoryIQ — Smart Manufacturing Intelligence (Executive Overview)."""

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from utils import get_ai4i_summary, get_operational_bundle


st.set_page_config(
    page_title="FactoryIQ — Executive Overview",
    page_icon="🏭",
    layout="wide",
)

st.title("🏭 FactoryIQ — Smart Manufacturing Intelligence")
st.caption(
    "Executive Overview | Strictly separates **SIMULATED 2025 Fleet KPIs** (12 machines, 3 lines) "
    "from the **AI4I 2020 Synthetic Benchmark Dataset** (10,000 observations)."
)

bundle = get_operational_bundle()
fleet = bundle["fleet_kpis"]
machine_df = bundle["machine_kpis"]
line_df = bundle["line_kpis"]
ai4i = get_ai4i_summary()

# Sidebar filters
st.sidebar.header("Fleet Filters (SIMULATED)")
selected_lines = st.sidebar.multiselect(
    "Production Line",
    options=sorted(machine_df["production_line"].unique()),
    default=sorted(machine_df["production_line"].unique()),
)
selected_crit = st.sidebar.multiselect(
    "Machine Criticality",
    options=["High", "Medium", "Low"],
    default=["High", "Medium", "Low"],
)

filtered_m = machine_df[
    machine_df["production_line"].isin(selected_lines)
    & machine_df["criticality"].isin(selected_crit)
]

if filtered_m.empty:
    st.warning("No machines match the current sidebar filters. Please select at least one line and criticality.")
    st.stop()

# Filtered KPI calculations
tot_actual = int(filtered_m["total_actual_units"].sum())
tot_planned = int(filtered_m["total_planned_units"].sum())
eff_pct = (tot_actual / tot_planned * 100) if tot_planned else 0.0
tot_defects = int(filtered_m["total_defect_units"].sum())
tot_inspected = int(filtered_m["total_units_inspected"].sum())
defect_pct = (tot_defects / tot_inspected * 100) if tot_inspected else 0.0
tot_maint = float(filtered_m["total_maint_cost_usd"].sum())
tot_dt_hrs = float(filtered_m["total_downtime_hours"].sum())
tot_unp_fail = int(filtered_m["unplanned_failure_count"].sum())
tot_run_hrs = float(filtered_m["total_run_hours"].sum())
fleet_mtbf = (tot_run_hrs / tot_unp_fail) if tot_unp_fail else 0.0

st.subheader("Plant-Wide Performance KPIs (SIMULATED 2025 Fleet)")
c1, c2, c3, c4, c5, c6 = st.columns(6)
c1.metric("Actual Production", f"{tot_actual:,}")
c2.metric("Production Efficiency", f"{eff_pct:.2f}%")
c3.metric("Defect Rate", f"{defect_pct:.2f}%")
c4.metric("Maintenance Cost", f"${tot_maint:,.0f}")
c5.metric("Total Downtime", f"{tot_dt_hrs:,.1f} hrs")
c6.metric("AI4I Failure Rate*", f"{ai4i['failure_rate_pct']:.2f}%", help="UCI AI4I 2020 Benchmark (10,000 observations)")

st.divider()

col_left, col_right = st.columns(2)

with col_left:
    st.subheader("Production Line Efficiency vs. Utilisation (SIMULATED)")
    line_filtered = line_df[line_df["production_line"].isin(selected_lines)]
    fig_line = go.Figure()
    fig_line.add_trace(
        go.Bar(
            name="Efficiency (%)",
            x=line_filtered["production_line"],
            y=line_filtered["efficiency_pct"],
            marker_color="#1d3557",
            text=line_filtered["efficiency_pct"].map(lambda v: f"{v:.1f}%"),
            textposition="outside",
        )
    )
    fig_line.add_trace(
        go.Bar(
            name="Utilisation (%)",
            x=line_filtered["production_line"],
            y=line_filtered["utilisation_pct"],
            marker_color="#2a9d8f",
            text=line_filtered["utilisation_pct"].map(lambda v: f"{v:.1f}%"),
            textposition="outside",
        )
    )
    fig_line.update_layout(
        barmode="group",
        yaxis_range=[0, 108],
        yaxis_title="Percentage (%)",
        height=380,
        margin=dict(t=20, b=20),
    )
    st.plotly_chart(fig_line, width="stretch")

with col_right:
    st.subheader("Preventive vs. Corrective Maintenance Cost by Machine (SIMULATED)")
    maint_melt = filtered_m.melt(
        id_vars=["machine_id", "machine_name"],
        value_vars=["corrective_maint_cost_usd", "preventive_maint_cost_usd"],
        var_name="Type",
        value_name="Cost (USD)",
    )
    maint_melt["Type"] = maint_melt["Type"].map(
        {
            "corrective_maint_cost_usd": "Corrective",
            "preventive_maint_cost_usd": "Preventive",
        }
    )
    fig_maint = px.bar(
        maint_melt,
        x="machine_id",
        y="Cost (USD)",
        color="Type",
        color_discrete_map={"Corrective": "#e76f51", "Preventive": "#2a9d8f"},
        height=380,
    )
    fig_maint.update_layout(margin=dict(t=20, b=20), xaxis_title="Machine ID")
    st.plotly_chart(fig_maint, width="stretch")

st.subheader("Machine Fleet Scorecard (SIMULATED 2025)")
scorecard_cols = [
    "machine_id",
    "machine_name",
    "production_line",
    "criticality",
    "production_efficiency_pct",
    "machine_utilisation_pct",
    "unplanned_failure_count",
    "mtbf_hours",
    "mttr_hours",
    "total_maint_cost_usd",
    "defect_rate_pct",
]
st.dataframe(
    filtered_m[scorecard_cols].sort_values("unplanned_failure_count", ascending=False),
    width="stretch",
    hide_index=True,
)

st.info(
    f"**Fleet Reliability Snapshot (SIMULATED):** Filtered fleet MTBF is **{fleet_mtbf:,.1f} run hrs/failure** "
    f"across **{tot_unp_fail}** unplanned failures. Use the left navigation menu to explore **Machine Health**, "
    f"**Failure Prediction**, **Maintenance Planner**, and **Business Insights**."
)

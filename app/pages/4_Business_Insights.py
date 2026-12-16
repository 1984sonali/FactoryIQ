"""Page 4 — Business Insights, Model Scorecard & Operational Recommendations."""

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

from utils import get_ai4i_summary, get_operational_bundle, get_trained_model_bundle


st.set_page_config(page_title="FactoryIQ — Business Insights", page_icon="📊", layout="wide")
st.title("📊 Business Insights & Executive Recommendations")
st.caption(
    "Synthesises verified findings while maintaining strict transparency between the "
    "**AI4I 2020 Synthetic Benchmark** and the **SIMULATED 2025 Operational Fleet**."
)

bundle = get_operational_bundle()
fleet = bundle["fleet_kpis"]
line_df = bundle["line_kpis"]
ai4i = get_ai4i_summary()
_, metadata = get_trained_model_bundle()

tab1, tab2, tab3 = st.tabs([
    "1. Benchmark vs. Simulated Findings",
    "2. ML Model Scorecard",
    "3. Strategic Recommendations",
])

with tab1:
    c_left, c_right = st.columns(2)
    with c_left:
        st.subheader("Part A — AI4I 2020 Benchmark Insights")
        st.markdown(
            f"""
            - **Overall Failure Rate:** **{ai4i['failure_rate_pct']:.2f}%** (`{ai4i['total_failures']}` / `{ai4i['total_observations']:,}`, 95% Wilson CI: `[3.05%, 3.76%]`).
            - **Tool Wear Inflection:** Failure rate jumps from **2.20%** (`0–80 min`) and **2.19%** (`81–160 min`) to **6.80%** (`>160 min`) — over **3× higher** ($\\chi^2 = 124.0$, $p < 10^{{-26}}$).
            - **Product Variant Effect:** Low-quality (`L`) runs experience **3.92%** failures vs. `M` (**2.77%**) and `H` (**2.09%**) ($p = 0.001$).
            - **Top Failure Modes:** Heat Dissipation (`HDF: 115`), Overstrain (`OSF: 98`), Power (`PWF: 95`), Tool Wear (`TWF: 46`).
            """
        )

    with c_right:
        st.subheader("Part B — SIMULATED 2025 Fleet Insights")
        st.markdown(
            f"""
            - **Production Efficiency:** **{fleet['production_efficiency_pct']:.2f}%** (`{fleet['total_actual_units']:,}` / `{fleet['total_planned_units']:,}` units).
            - **Reliability:** Fleet MTBF is **{fleet['mtbf_hours']:,.1f} run hrs** and MTTR is **{fleet['mttr_hours']:.2f} hrs** across **{fleet['unplanned_failure_count']}** unplanned failures.
            - **Reactive Maintenance Dominance:** Corrective work orders consume **\\${fleet['corrective_maint_cost_usd']:,.0f}** (**{fleet['corrective_cost_share_pct']:.1f}%**) of total maintenance spend (`\\${fleet['total_maint_cost_usd']:,.0f}`).
            - **Line-B Hotspot:** Highest defect rate and lowest efficiency due to older installed assets (`2017–2019`).
            """
        )

    st.subheader("Production Line Quality & Maintenance Comparison (SIMULATED)")
    fig_line = px.bar(
        line_df,
        x="production_line",
        y="defect_rate_pct",
        color="production_line",
        text=line_df["defect_rate_pct"].map(lambda v: f"{v:.2f}%"),
        labels={"production_line": "Production Line", "defect_rate_pct": "Defect Rate (%)"},
        height=340,
    )
    fig_line.update_layout(showlegend=False)
    st.plotly_chart(fig_line, width="stretch")

with tab2:
    st.subheader(f"Holdout Model Comparison — Winner: {metadata.get('best_model_name', 'Gradient Boosting')}")
    comp_df = pd.DataFrame(metadata.get("model_comparison", []))
    if not comp_df.empty:
        st.dataframe(comp_df, width="stretch", hide_index=True)
        fig_m = px.bar(
            comp_df.melt(
                id_vars=["model"],
                value_vars=["test_pr_auc", "test_roc_auc", "test_f1"],
                var_name="Metric",
                value_name="Score",
            ),
            x="model",
            y="Score",
            color="Metric",
            barmode="group",
            height=360,
        )
        fig_m.update_layout(yaxis_range=[0, 1.05], xaxis_title="Candidate Classifier")
        st.plotly_chart(fig_m, width="stretch")

    st.info(
        "**Why PR-AUC matters:** On an imbalanced dataset (3.39% failures), Logistic Regression achieves a high "
        "ROC-AUC (`0.9385`) yet low Precision (`0.1791`) and PR-AUC (`0.4297`). Gradient Boosting achieves "
        "**PR-AUC `0.8983`** and **Precision `0.9483`**, drastically reducing false maintenance alarms."
    )

with tab3:
    st.subheader("Prioritised Operational Recommendations")
    st.markdown(
        """
        1. **Enforce Proactive Tool-Change Alerts Around 150–160 Minutes (AI4I Insight):**
           Failure risk more than triples past 160 minutes of tool wear. Adding automated tool-wear alarms directly targets Tool Wear (`TWF`) and Overstrain (`OSF`) failures.
        2. **Monitor Composite Physics Signals (`temp_diff_k`, `power_w`, `overstrain_index`):**
           All three engineered physical features rank in the Top 5 global SHAP drivers. Shop-floor monitoring should track temperature differential and load-wear product rather than raw temperature alone.
        3. **Shift Line-B from Corrective to Condition-Based Maintenance (Simulated Fleet):**
           With corrective repairs driving **80.9%** of maintenance cost, prioritising high-criticality Line-B mills (`MCH-06`, `MCH-05`) within weekly inspection capacity targets the highest financial risk exposure.
        4. **Pair Dimensional Quality Audits with Maintenance on Line-B (Simulated Fleet):**
           Targeting Line-B's elevated defect rate alongside spindle/tooling checks improves both quality yield and machine reliability simultaneously.
        """
    )

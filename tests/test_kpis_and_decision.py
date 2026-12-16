"""Tests for manufacturing KPI calculations and maintenance decision support."""

import pandas as pd
import pytest

from src.business_logic.decision_support import (
    build_fleet_inspection_priority_list,
    classify_risk_tier,
    recommend_action_for_observation,
)
from src.business_logic.kpis import (
    AI4I_CLEANED_PATH,
    compute_ai4i_kpis,
    compute_fleet_kpis,
    compute_line_kpis,
    compute_machine_kpis,
    load_operational_datasets,
)


def test_ai4i_kpis_accuracy():
    df = pd.read_csv(AI4I_CLEANED_PATH)
    kpis = compute_ai4i_kpis(df)
    assert kpis["total_observations"] == 10000
    assert kpis["total_failures"] == 339
    assert kpis["failure_rate_pct"] == pytest.approx(3.39, abs=0.01)


def test_fleet_machine_and_line_kpi_consistency():
    ops = load_operational_datasets()
    fleet = compute_fleet_kpis(ops)
    machine_df = compute_machine_kpis(ops)
    line_df = compute_line_kpis(machine_df)

    assert len(machine_df) == 12
    assert len(line_df) == 3
    assert int(machine_df["total_actual_units"].sum()) == fleet["total_actual_units"]
    assert int(line_df["actual_units"].sum()) == fleet["total_actual_units"]
    assert float(machine_df["total_maint_cost_usd"].sum()) == pytest.approx(
        fleet["total_maint_cost_usd"], abs=0.05
    )
    assert 0 < fleet["production_efficiency_pct"] <= 105
    assert 0 < fleet["defect_rate_pct"] < 15
    assert fleet["mtbf_hours"] > 0
    assert fleet["mttr_hours"] > 0


def test_risk_tier_classification_and_bounds():
    assert classify_risk_tier(0.85) == "High Risk"
    assert classify_risk_tier(0.50) == "High Risk"
    assert classify_risk_tier(0.25) == "Medium Risk"
    assert classify_risk_tier(0.05) == "Low Risk"

    with pytest.raises(ValueError):
        classify_risk_tier(1.2)
    with pytest.raises(ValueError):
        classify_risk_tier(-0.1)


def test_decision_support_capacity_constraint():
    rec = recommend_action_for_observation(
        probability=0.80,
        criticality="High",
        hourly_downtime_cost_usd=1000.0,
        inspection_cost_usd=200.0,
        avg_repair_hours=3.0,
    )
    assert rec["risk_tier"] == "High Risk"
    assert rec["expected_risk_exposure_usd"] == pytest.approx(2400.0, abs=0.01)
    assert rec["net_inspection_value_usd"] == pytest.approx(2200.0, abs=0.01)

    schedule = build_fleet_inspection_priority_list(weekly_capacity=3, save_csv=False)
    assert len(schedule) == 12
    scheduled_this_week = (
        schedule["capacity_schedule_slot"] == "Schedule This Week (Within Capacity)"
    ).sum()
    assert scheduled_this_week <= 3

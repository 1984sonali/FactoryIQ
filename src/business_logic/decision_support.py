"""Maintenance Decision-Support & Inspection Prioritisation Layer for FactoryIQ.

Combines ML failure-probability estimates with operational context:
  - Machine criticality (High / Medium / Low)
  - Estimated unplanned downtime cost impact (MTTR * hourly downtime cost)
  - Inspection cost
  - Weekly maintenance team capacity

IMPORTANT TRANSPARENCY NOTES
----------------------------
1. A "High Risk" or "Medium Risk" classification indicates elevated statistical
   failure probability under current operating conditions; it does NOT
   guarantee that a failure will occur.
2. Risk thresholds (High >= 0.50, Medium >= 0.15, Low < 0.15) are grounded in
   Phase 7 holdout validation (at 0.50, Gradient Boosting achieved 94.83%
   Precision and 80.88% Recall) combined with operational safety margin for
   early preventive checks.
3. The fleet inspection priority list pairs the 12 SIMULATED machines with
   representative AI4I sensor snapshots (`DEMO_SNAPSHOT`) solely to demonstrate
   how ML risk scores integrate with maintenance planning.
"""

from pathlib import Path
import numpy as np
import pandas as pd

from src.business_logic.kpis import compute_machine_kpis, load_operational_datasets
from src.models.predict import load_model_and_metadata, predict_batch


PROJECT_ROOT = Path(__file__).resolve().parents[2]
AI4I_CLEANED_PATH = PROJECT_ROOT / "data" / "processed" / "ai4i_cleaned.csv"
PRIORITY_OUTPUT_PATH = PROJECT_ROOT / "data" / "processed" / "inspection_priority_list.csv"

HIGH_RISK_THRESHOLD = 0.50
MEDIUM_RISK_THRESHOLD = 0.15

CRITICALITY_WEIGHT = {
    "High": 1.35,
    "Medium": 1.00,
    "Low": 0.75,
}


def classify_risk_tier(probability: float) -> str:
    """Map predicted failure probability to an actionable risk category."""
    if not (0.0 <= float(probability) <= 1.0):
        raise ValueError(f"probability must be in [0, 1], got {probability}")
    if probability >= HIGH_RISK_THRESHOLD:
        return "High Risk"
    if probability >= MEDIUM_RISK_THRESHOLD:
        return "Medium Risk"
    return "Low Risk"


def recommend_action_for_observation(
    probability: float,
    criticality: str = "High",
    hourly_downtime_cost_usd: float = 950.0,
    inspection_cost_usd: float = 220.0,
    avg_repair_hours: float = 3.4,
) -> dict:
    """Compute risk tier, expected financial exposure, and plain-language guidance."""
    risk_tier = classify_risk_tier(probability)
    crit_weight = CRITICALITY_WEIGHT.get(criticality, 1.0)

    potential_downtime_impact = round(float(avg_repair_hours) * float(hourly_downtime_cost_usd), 2)
    expected_risk_exposure = round(float(probability) * potential_downtime_impact, 2)
    net_inspection_value = round(expected_risk_exposure - float(inspection_cost_usd), 2)

    # Bounded 0–100 priority score blending ML probability (60%) and criticality/cost (40%)
    cost_factor = min(1.0, potential_downtime_impact / 4500.0)
    raw_score = (0.60 * float(probability) + 0.25 * (crit_weight / 1.35) * float(probability) + 0.15 * cost_factor * float(probability))
    priority_score = round(min(100.0, raw_score * 100.0 + (12.0 if risk_tier == "High Risk" else 4.0 if risk_tier == "Medium Risk" else 0.0)), 1)

    if risk_tier == "High Risk":
        action = "Immediate Inspection Recommended"
        explanation = (
            f"Elevated failure probability ({probability:.1%}) on a {criticality}-criticality asset. "
            f"Estimated unplanned downtime exposure (~${potential_downtime_impact:,.0f}) far exceeds "
            f"inspection cost (${inspection_cost_usd:,.0f}). Note: High risk indicates elevated probability, not certainty."
        )
    elif risk_tier == "Medium Risk":
        action = "Schedule Preventive Inspection"
        explanation = (
            f"Moderate failure probability ({probability:.1%}) warrants a planned check during the next "
            f"maintenance window, especially given ${potential_downtime_impact:,.0f} potential downtime impact."
        )
    else:
        action = "Routine Monitoring"
        explanation = (
            f"Low estimated failure probability ({probability:.1%}). Continue standard monthly preventive "
            f"maintenance cadence and sensor monitoring."
        )

    return {
        "risk_tier": risk_tier,
        "priority_score": priority_score,
        "potential_downtime_impact_usd": potential_downtime_impact,
        "expected_risk_exposure_usd": expected_risk_exposure,
        "net_inspection_value_usd": net_inspection_value,
        "recommended_action": action,
        "explanation": explanation,
    }


def build_fleet_inspection_priority_list(
    weekly_capacity: int = 4,
    save_csv: bool = True,
) -> pd.DataFrame:
    """Create a capacity-aware prioritised inspection list across the 12 simulated machines."""
    ops = load_operational_datasets()
    machine_kpis = compute_machine_kpis(ops).sort_values("machine_id").reset_index(drop=True)
    ai4i_df = pd.read_csv(AI4I_CLEANED_PATH)
    model, _ = load_model_and_metadata()

    # Score all AI4I observations and pick deterministic representative snapshots
    # covering realistic Low, Medium, and High operating states for the 12 machines.
    scored_ai4i = ai4i_df.copy()
    scored_ai4i["pred_prob"] = predict_batch(scored_ai4i, model=model)

    high_pool = scored_ai4i[scored_ai4i["pred_prob"] >= 0.65].sort_values("udi")
    med_pool = scored_ai4i[
        (scored_ai4i["pred_prob"] >= 0.18) & (scored_ai4i["pred_prob"] < 0.48)
    ].sort_values("udi")
    low_pool = scored_ai4i[scored_ai4i["pred_prob"] < 0.08].sort_values("udi")

    # Assign higher-stress snapshots to older/higher-failure simulated machines for coherent demo
    ranked_machines = machine_kpis.sort_values(
        ["unplanned_failure_count", "install_year"], ascending=[False, True]
    ).reset_index(drop=True)

    rows = []
    for idx, m in ranked_machines.iterrows():
        if idx < 3:
            snap = high_pool.iloc[idx * 7]
        elif idx < 6:
            snap = med_pool.iloc[(idx - 3) * 3]
        else:
            snap = low_pool.iloc[(idx - 6) * 25]

        prob = float(snap["pred_prob"])
        decision = recommend_action_for_observation(
            probability=prob,
            criticality=str(m["criticality"]),
            hourly_downtime_cost_usd=float(m["hourly_downtime_cost_usd"]),
            inspection_cost_usd=float(m["inspection_cost_usd"]),
            avg_repair_hours=float(m["mttr_hours"]),
        )

        # Plain-language sensor trigger summary
        reasons = []
        if float(snap["tool_wear_min"]) > 160:
            reasons.append(f"High tool wear ({int(snap['tool_wear_min'])} min)")
        if float(snap["temp_diff_k"]) < 8.6:
            reasons.append(f"Narrow temp gap ({float(snap['temp_diff_k']):.1f} K)")
        if float(snap["torque_nm"]) > 52:
            reasons.append(f"High torque ({float(snap['torque_nm']):.1f} Nm)")
        if float(snap["power_w"]) > 8500 or float(snap["power_w"]) < 3600:
            reasons.append(f"Extreme power ({float(snap['power_w']):.0f} W)")
        if not reasons:
            reasons.append("Operating sensors within nominal limits")

        rows.append(
            {
                "machine_id": m["machine_id"],
                "machine_name": m["machine_name"],
                "production_line": m["production_line"],
                "criticality": m["criticality"],
                "unplanned_failures_2025": int(m["unplanned_failure_count"]),
                "mttr_hours": float(m["mttr_hours"]),
                "hourly_downtime_cost_usd": float(m["hourly_downtime_cost_usd"]),
                "inspection_cost_usd": float(m["inspection_cost_usd"]),
                "sample_udi": int(snap["udi"]),
                "tool_wear_min": int(snap["tool_wear_min"]),
                "torque_nm": round(float(snap["torque_nm"]), 2),
                "temp_diff_k": round(float(snap["temp_diff_k"]), 2),
                "power_w": round(float(snap["power_w"]), 1),
                "predicted_failure_prob": round(prob, 4),
                "risk_tier": decision["risk_tier"],
                "priority_score": decision["priority_score"],
                "potential_downtime_impact_usd": decision["potential_downtime_impact_usd"],
                "expected_risk_exposure_usd": decision["expected_risk_exposure_usd"],
                "net_inspection_value_usd": decision["net_inspection_value_usd"],
                "recommended_action": decision["recommended_action"],
                "sensor_drivers": "; ".join(reasons),
                "snapshot_note": "SIMULATED_FLEET_PLUS_AI4I_DEMO_SNAPSHOT",
            }
        )

    priority_df = (
        pd.DataFrame(rows)
        .sort_values(["priority_score", "expected_risk_exposure_usd"], ascending=False)
        .reset_index(drop=True)
    )
    priority_df.insert(0, "inspection_rank", range(1, len(priority_df) + 1))

    # Apply weekly maintenance team capacity constraint
    slots = []
    for i, row in priority_df.iterrows():
        if row["risk_tier"] == "Low Risk":
            slots.append("Monitor Only")
        elif i < weekly_capacity:
            slots.append("Schedule This Week (Within Capacity)")
        else:
            slots.append("Queue Next Week (Capacity Overflow)")
    priority_df["capacity_schedule_slot"] = slots

    if save_csv:
        PRIORITY_OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
        priority_df.to_csv(PRIORITY_OUTPUT_PATH, index=False)

    return priority_df


if __name__ == "__main__":
    df_out = build_fleet_inspection_priority_list(weekly_capacity=4, save_csv=True)
    print(f"Saved prioritised inspection list to: {PRIORITY_OUTPUT_PATH}")
    print(
        df_out[
            [
                "inspection_rank",
                "machine_id",
                "production_line",
                "criticality",
                "predicted_failure_prob",
                "risk_tier",
                "priority_score",
                "expected_risk_exposure_usd",
                "capacity_schedule_slot",
            ]
        ].to_string(index=False)
    )

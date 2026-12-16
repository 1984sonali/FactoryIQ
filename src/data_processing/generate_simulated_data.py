"""Generate clearly labelled SIMULATED factory operational datasets for FactoryIQ.

IMPORTANT DATA TRANSPARENCY NOTICE
----------------------------------
All CSV files produced by this script are SIMULATED operational datasets created
solely for portfolio demonstration of relational SQL modelling, KPI reporting,
maintenance cost analysis, and BI dashboards. They are strictly separated from
the UCI AI4I 2020 benchmark dataset (`data/raw/ai4i2020.csv`) and must NEVER be
presented as actual factory results.

All generation assumptions are documented in `data/DATASET_DOCUMENTATION.md`.
"""

from pathlib import Path
import numpy as np
import pandas as pd


RANDOM_SEED = 42
PROJECT_ROOT = Path(__file__).resolve().parents[2]
SIMULATED_DIR = PROJECT_ROOT / "data" / "simulated"


def create_machines_table() -> pd.DataFrame:
    """Create 12 simulated machines across 3 production lines."""
    rows = [
        ("MCH-01", "CNC Mill A1", "Line-A", "CNC Milling", 2022, "High", 950.0, 220.0),
        ("MCH-02", "CNC Mill A2", "Line-A", "CNC Milling", 2021, "High", 900.0, 210.0),
        ("MCH-03", "CNC Lathe A3", "Line-A", "CNC Turning", 2023, "Medium", 650.0, 160.0),
        ("MCH-04", "Grinder A4", "Line-A", "Precision Grinding", 2020, "Low", 480.0, 130.0),
        ("MCH-05", "CNC Mill B1", "Line-B", "CNC Milling", 2018, "High", 1100.0, 240.0),
        ("MCH-06", "CNC Mill B2", "Line-B", "CNC Milling", 2017, "High", 1150.0, 250.0),
        ("MCH-07", "CNC Lathe B3", "Line-B", "CNC Turning", 2019, "Medium", 700.0, 170.0),
        ("MCH-08", "Grinder B4", "Line-B", "Precision Grinding", 2018, "Medium", 620.0, 150.0),
        ("MCH-09", "CNC Mill C1", "Line-C", "CNC Milling", 2020, "High", 980.0, 220.0),
        ("MCH-10", "CNC Lathe C2", "Line-C", "CNC Turning", 2021, "Medium", 680.0, 165.0),
        ("MCH-11", "Grinder C3", "Line-C", "Precision Grinding", 2019, "Low", 500.0, 135.0),
        ("MCH-12", "CNC Mill C4", "Line-C", "CNC Milling", 2022, "Low", 520.0, 140.0),
    ]
    df = pd.DataFrame(
        rows,
        columns=[
            "machine_id",
            "machine_name",
            "production_line",
            "machine_type",
            "install_year",
            "criticality",
            "hourly_downtime_cost_usd",
            "inspection_cost_usd",
        ],
    )
    df["data_source"] = "SIMULATED"
    return df


def create_production_records(
    machines_df: pd.DataFrame, rng: np.random.Generator
) -> pd.DataFrame:
    """Create daily production logs for all weekdays in 2025."""
    workdays = pd.bdate_range("2025-01-01", "2025-12-31")
    records = []
    prod_counter = 1

    for _, m in machines_df.iterrows():
        age = 2025 - int(m["install_year"])
        # Older machines experience slightly lower utilisation and efficiency
        base_util = max(0.76, 0.92 - 0.015 * age)
        base_eff = max(0.82, 0.96 - 0.012 * age)
        base_planned = 220 if m["machine_type"] == "CNC Milling" else 180

        for dt in workdays:
            scheduled_hours = 16.0  # Two 8-hour shifts per workday
            util = float(np.clip(rng.normal(base_util, 0.04), 0.55, 0.98))
            actual_run_hours = round(scheduled_hours * util, 2)

            planned_units = int(rng.integers(base_planned - 15, base_planned + 20))
            eff = float(np.clip(rng.normal(base_eff, 0.045), 0.65, 1.02))
            actual_units = int(round(planned_units * eff))

            records.append(
                {
                    "production_id": f"PROD-{prod_counter:05d}",
                    "production_date": dt.strftime("%Y-%m-%d"),
                    "machine_id": m["machine_id"],
                    "production_line": m["production_line"],
                    "shift": "Full Day (2 Shifts)",
                    "scheduled_hours": scheduled_hours,
                    "actual_run_hours": actual_run_hours,
                    "planned_units": planned_units,
                    "actual_units": actual_units,
                    "data_source": "SIMULATED",
                }
            )
            prod_counter += 1

    return pd.DataFrame(records)


def create_downtime_and_maintenance(
    machines_df: pd.DataFrame, rng: np.random.Generator
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Create event-level downtime records (supporting MTBF/MTTR) and maintenance logs."""
    workdays = pd.bdate_range("2025-01-01", "2025-12-31")
    downtime_rows = []
    maintenance_rows = []
    dt_counter = 1
    mnt_counter = 1

    failure_reasons = [
        "Heat Dissipation Fault",
        "Tool Wear Failure",
        "Mechanical Overstrain",
        "Power Supply Fault",
    ]
    teams = ["Team Alpha", "Team Beta", "Team Gamma"]

    for _, m in machines_df.iterrows():
        age = 2025 - int(m["install_year"])
        # Expected annual unplanned failures scale with machine age
        expected_failures = max(4, int(round(4 + 1.8 * age)))
        n_failures = int(rng.poisson(expected_failures))
        n_failures = max(3, min(n_failures, 26))

        failure_days = sorted(rng.choice(workdays, size=n_failures, replace=False))
        for day in failure_days:
            day_ts = pd.Timestamp(day)
            start_hour = int(rng.integers(6, 20))
            start_min = int(rng.integers(0, 60))
            start_ts = day_ts + pd.Timedelta(hours=start_hour, minutes=start_min)

            # Repair duration between 1.0 and 7.5 hours (longer on older machines)
            repair_hours = round(
                float(np.clip(rng.gamma(shape=2.4, scale=0.8 + 0.12 * age), 0.75, 8.5)),
                2,
            )
            end_ts = start_ts + pd.Timedelta(hours=repair_hours)
            reason = str(rng.choice(failure_reasons, p=[0.34, 0.22, 0.24, 0.20]))
            est_cost = round(repair_hours * float(m["hourly_downtime_cost_usd"]), 2)

            dt_id = f"DT-{dt_counter:04d}"
            downtime_rows.append(
                {
                    "downtime_id": dt_id,
                    "machine_id": m["machine_id"],
                    "start_timestamp": start_ts.strftime("%Y-%m-%d %H:%M:%S"),
                    "end_timestamp": end_ts.strftime("%Y-%m-%d %H:%M:%S"),
                    "downtime_hours": repair_hours,
                    "downtime_category": "Unplanned Failure",
                    "failure_reason": reason,
                    "repair_hours": repair_hours,
                    "estimated_cost_usd": est_cost,
                    "data_source": "SIMULATED",
                }
            )
            dt_counter += 1

            # Corresponding corrective maintenance work order
            labor_cost = round(repair_hours * float(rng.uniform(75.0, 115.0)), 2)
            parts_cost = round(float(rng.uniform(180.0, 950.0)) * (1 + 0.08 * age), 2)
            maintenance_rows.append(
                {
                    "maintenance_id": f"MNT-{mnt_counter:04d}",
                    "machine_id": m["machine_id"],
                    "maintenance_date": day_ts.strftime("%Y-%m-%d"),
                    "maintenance_type": "Corrective",
                    "downtime_id": dt_id,
                    "labor_cost_usd": labor_cost,
                    "parts_cost_usd": parts_cost,
                    "total_cost_usd": round(labor_cost + parts_cost, 2),
                    "technician_team": str(rng.choice(teams)),
                    "data_source": "SIMULATED",
                }
            )
            mnt_counter += 1

        # Monthly preventive maintenance (12 scheduled events per machine in 2025)
        for month in range(1, 13):
            pm_day = pd.Timestamp(year=2025, month=month, day=min(15, 28))
            if pm_day.weekday() >= 5:
                pm_day += pd.Timedelta(days=7 - pm_day.weekday())
            start_ts = pm_day + pd.Timedelta(hours=6, minutes=0)
            pm_hours = round(float(rng.uniform(1.0, 2.5)), 2)
            end_ts = start_ts + pd.Timedelta(hours=pm_hours)

            dt_id = f"DT-{dt_counter:04d}"
            downtime_rows.append(
                {
                    "downtime_id": dt_id,
                    "machine_id": m["machine_id"],
                    "start_timestamp": start_ts.strftime("%Y-%m-%d %H:%M:%S"),
                    "end_timestamp": end_ts.strftime("%Y-%m-%d %H:%M:%S"),
                    "downtime_hours": pm_hours,
                    "downtime_category": "Planned Maintenance",
                    "failure_reason": "Scheduled Preventive Service",
                    "repair_hours": np.nan,
                    "estimated_cost_usd": round(
                        pm_hours * float(m["hourly_downtime_cost_usd"]) * 0.35, 2
                    ),
                    "data_source": "SIMULATED",
                }
            )
            dt_counter += 1

            labor_cost = round(pm_hours * float(rng.uniform(65.0, 90.0)), 2)
            parts_cost = round(float(rng.uniform(80.0, 260.0)), 2)
            maintenance_rows.append(
                {
                    "maintenance_id": f"MNT-{mnt_counter:04d}",
                    "machine_id": m["machine_id"],
                    "maintenance_date": pm_day.strftime("%Y-%m-%d"),
                    "maintenance_type": "Preventive",
                    "downtime_id": dt_id,
                    "labor_cost_usd": labor_cost,
                    "parts_cost_usd": parts_cost,
                    "total_cost_usd": round(labor_cost + parts_cost, 2),
                    "technician_team": str(rng.choice(teams)),
                    "data_source": "SIMULATED",
                }
            )
            mnt_counter += 1

    downtime_df = pd.DataFrame(downtime_rows).sort_values(
        ["machine_id", "start_timestamp"]
    ).reset_index(drop=True)
    maintenance_df = pd.DataFrame(maintenance_rows).sort_values(
        ["maintenance_date", "machine_id"]
    ).reset_index(drop=True)
    return downtime_df, maintenance_df


def create_quality_inspections(
    machines_df: pd.DataFrame, rng: np.random.Generator
) -> pd.DataFrame:
    """Create weekly/twice-weekly batch quality inspection logs across 2025."""
    inspection_dates = pd.bdate_range("2025-01-03", "2025-12-31", freq="2B")
    defect_types = ["Dimensional Tolerance", "Surface Finish", "Tool Mark"]
    rows = []
    qc_counter = 1

    # Line-B has older machines -> slightly higher simulated defect probability
    line_defect_base = {"Line-A": 0.016, "Line-B": 0.031, "Line-C": 0.022}

    for _, m in machines_df.iterrows():
        base_rate = line_defect_base[m["production_line"]]
        age = 2025 - int(m["install_year"])
        p_defect = min(0.06, base_rate + 0.002 * max(0, age - 3))

        for dt in inspection_dates:
            units_inspected = int(rng.integers(80, 160))
            defect_units = int(rng.binomial(units_inspected, p_defect))
            product_type = str(rng.choice(["L", "M", "H"], p=[0.60, 0.30, 0.10]))
            primary_defect = (
                "No Defect"
                if defect_units == 0
                else str(rng.choice(defect_types, p=[0.45, 0.35, 0.20]))
            )
            rows.append(
                {
                    "inspection_id": f"QC-{qc_counter:05d}",
                    "inspection_date": dt.strftime("%Y-%m-%d"),
                    "machine_id": m["machine_id"],
                    "production_line": m["production_line"],
                    "product_type": product_type,
                    "units_inspected": units_inspected,
                    "defect_units": defect_units,
                    "primary_defect_type": primary_defect,
                    "data_source": "SIMULATED",
                }
            )
            qc_counter += 1

    return pd.DataFrame(rows)


def generate_all_simulated_datasets() -> dict[str, pd.DataFrame]:
    """Generate and save all 5 simulated operational CSV files."""
    SIMULATED_DIR.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(RANDOM_SEED)

    machines_df = create_machines_table()
    production_df = create_production_records(machines_df, rng)
    downtime_df, maintenance_df = create_downtime_and_maintenance(machines_df, rng)
    quality_df = create_quality_inspections(machines_df, rng)

    datasets = {
        "machines": machines_df,
        "production_records": production_df,
        "downtime_records": downtime_df,
        "maintenance_records": maintenance_df,
        "quality_inspections": quality_df,
    }

    for name, df in datasets.items():
        out_path = SIMULATED_DIR / f"{name}.csv"
        df.to_csv(out_path, index=False)
        print(f"Saved SIMULATED table: {out_path.name:26s} ({len(df):,} rows x {df.shape[1]} cols)")

    return datasets


if __name__ == "__main__":
    generate_all_simulated_datasets()

"""Export clean, Star-Schema Power BI tables from MySQL (`factoryiq`).

Exports ready-to-load CSV tables into `dashboards/powerbi_exports/` so Power BI
Desktop can either connect directly to MySQL (`factoryiq`) OR import these
pre-validated CSVs without fan-out / join multiplication.
"""

from pathlib import Path
import pandas as pd

from database.load_data import build_engine, get_mysql_config


PROJECT_ROOT = Path(__file__).resolve().parents[1]
EXPORT_DIR = PROJECT_ROOT / "dashboards" / "powerbi_exports"
PRIORITY_CSV = PROJECT_ROOT / "data" / "processed" / "inspection_priority_list.csv"


def build_date_dimension(start: str = "2025-01-01", end: str = "2025-12-31") -> pd.DataFrame:
    """Create a clean Power BI Date dimension table for 2025."""
    dates = pd.date_range(start, end, freq="D")
    return pd.DataFrame(
        {
            "date": dates.strftime("%Y-%m-%d"),
            "year": dates.year,
            "quarter": "Q" + dates.quarter.astype(str),
            "month_num": dates.month,
            "month_name": dates.strftime("%b"),
            "year_month": dates.strftime("%Y-%m"),
            "day_of_week": dates.strftime("%a"),
            "is_weekday": (dates.weekday < 5).astype(int),
        }
    )


def export_all_powerbi_tables() -> list[tuple[str, int]]:
    """Export all MySQL views, dimensions, and inspection priorities for Power BI."""
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    engine = build_engine(get_mysql_config(), include_database=True)

    queries = {
        "dim_machines.csv": "SELECT * FROM machines ORDER BY machine_id",
        "fact_machine_performance.csv": "SELECT * FROM vw_machine_performance ORDER BY machine_id",
        "fact_production_efficiency.csv": "SELECT * FROM vw_production_efficiency ORDER BY year_month_str, production_line",
        "fact_maintenance_expenditure.csv": "SELECT * FROM vw_maintenance_expenditure ORDER BY year_month_str, machine_id",
        "fact_downtime_analysis.csv": "SELECT * FROM vw_downtime_analysis ORDER BY machine_id, downtime_category",
        "fact_quality_performance.csv": "SELECT * FROM vw_quality_performance ORDER BY year_month_str, production_line, machine_id",
        "fact_ai4i_sensor_data.csv": (
            "SELECT udi, product_id, product_type, air_temp_c, process_temp_c, temp_diff_k, "
            "rotational_speed_rpm, torque_nm, tool_wear_min, power_w, overstrain_index, "
            "wear_stage, machine_failure, twf, hdf, pwf, osf, rnf "
            "FROM machine_sensor_data ORDER BY udi"
        ),
    }

    summary = []
    for filename, sql in queries.items():
        df = pd.read_sql(sql, engine)
        out_path = EXPORT_DIR / filename
        df.to_csv(out_path, index=False)
        summary.append((filename, len(df)))
        print(f"Exported {filename:34s} ({len(df):6,d} rows)")

    # Date dimension
    dim_date = build_date_dimension()
    dim_date.to_csv(EXPORT_DIR / "dim_date.csv", index=False)
    summary.append(("dim_date.csv", len(dim_date)))
    print(f"Exported {'dim_date.csv':34s} ({len(dim_date):6,d} rows)")

    # Inspection priority list (Phase 8 output)
    priority_df = pd.read_csv(PRIORITY_CSV)
    priority_df.to_csv(EXPORT_DIR / "fact_inspection_priority.csv", index=False)
    summary.append(("fact_inspection_priority.csv", len(priority_df)))
    print(f"Exported {'fact_inspection_priority.csv':34s} ({len(priority_df):6,d} rows)")

    return summary


if __name__ == "__main__":
    export_all_powerbi_tables()
    print(f"\nAll Power BI analytical exports saved to: {EXPORT_DIR}")

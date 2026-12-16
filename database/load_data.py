"""Load FactoryIQ datasets into MySQL (`factoryiq`) and verify row counts.

Reads MySQL connection credentials securely from `.env` (never hardcoded).
Usage:
    python database/load_data.py
"""

from pathlib import Path
from urllib.parse import quote_plus
import os
import sys

from dotenv import load_dotenv
import pandas as pd
from sqlalchemy import create_engine, text


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATABASE_DIR = PROJECT_ROOT / "database"
SCHEMA_SQL_PATH = DATABASE_DIR / "schema.sql"
VIEWS_SQL_PATH = DATABASE_DIR / "views.sql"

TABLE_SOURCES = [
    ("machine_sensor_data", PROJECT_ROOT / "data" / "processed" / "ai4i_cleaned.csv"),
    ("machines", PROJECT_ROOT / "data" / "simulated" / "machines.csv"),
    ("production_records", PROJECT_ROOT / "data" / "simulated" / "production_records.csv"),
    ("downtime_records", PROJECT_ROOT / "data" / "simulated" / "downtime_records.csv"),
    ("maintenance_records", PROJECT_ROOT / "data" / "simulated" / "maintenance_records.csv"),
    ("quality_inspections", PROJECT_ROOT / "data" / "simulated" / "quality_inspections.csv"),
]


def get_mysql_config() -> dict:
    """Load MySQL connection settings from .env and validate they are configured."""
    env_path = PROJECT_ROOT / ".env"
    if not env_path.exists():
        raise FileNotFoundError(
            "Missing `.env` file. Copy `.env.example` to `.env` and fill in your "
            "local MySQL username and password before running load_data.py."
        )

    load_dotenv(env_path)
    cfg = {
        "host": os.getenv("MYSQL_HOST", "localhost"),
        "port": int(os.getenv("MYSQL_PORT", "3306")),
        "user": os.getenv("MYSQL_USER", ""),
        "password": os.getenv("MYSQL_PASSWORD", ""),
        "database": os.getenv("MYSQL_DATABASE", "factoryiq"),
    }

    if not cfg["user"] or cfg["user"] == "your_mysql_username":
        raise ValueError("Please set MYSQL_USER in your local `.env` file.")
    if cfg["password"] == "your_mysql_password":
        raise ValueError("Please set MYSQL_PASSWORD in your local `.env` file.")

    return cfg


def build_engine(cfg: dict, include_database: bool = True):
    """Create a SQLAlchemy engine using PyMySQL with URL-escaped credentials."""
    user_enc = quote_plus(cfg["user"])
    pass_enc = quote_plus(cfg["password"])
    db_part = f"/{cfg['database']}" if include_database else ""
    url = f"mysql+pymysql://{user_enc}:{pass_enc}@{cfg['host']}:{cfg['port']}{db_part}?charset=utf8mb4"
    return create_engine(url, pool_pre_ping=True)


def execute_sql_script(engine, sql_path: Path) -> None:
    """Execute semicolon-separated SQL statements from a .sql file."""
    sql_text = sql_path.read_text(encoding="utf-8")
    # Strip single-line comments before splitting statements
    cleaned_lines = [
        line for line in sql_text.splitlines() if not line.strip().startswith("--")
    ]
    statements = [
        stmt.strip()
        for stmt in "\n".join(cleaned_lines).split(";")
        if stmt.strip()
    ]
    with engine.begin() as conn:
        for stmt in statements:
            conn.execute(text(stmt))


def load_all_tables(engine) -> list[dict]:
    """Load all 6 FactoryIQ CSVs into MySQL in FK-safe order and verify counts."""
    # Clear existing rows in reverse FK order so re-runs stay idempotent
    reverse_order = [
        "quality_inspections",
        "maintenance_records",
        "downtime_records",
        "production_records",
        "machines",
        "machine_sensor_data",
    ]
    with engine.begin() as conn:
        for table in reverse_order:
            conn.execute(text(f"DELETE FROM {table}"))

    validation_rows = []
    for table_name, csv_path in TABLE_SOURCES:
        if not csv_path.exists():
            raise FileNotFoundError(f"Source CSV not found: {csv_path}")

        df = pd.read_csv(csv_path)
        source_count = len(df)

        df.to_sql(
            name=table_name,
            con=engine,
            if_exists="append",
            index=False,
            chunksize=1000,
            method="multi",
        )

        with engine.connect() as conn:
            db_count = int(
                conn.execute(text(f"SELECT COUNT(*) FROM {table_name}")).scalar_one()
            )

        matched = source_count == db_count
        validation_rows.append(
            {
                "table": table_name,
                "source_rows": source_count,
                "db_rows": db_count,
                "match": matched,
            }
        )
        status = "OK" if matched else "MISMATCH"
        print(f"[{status}] {table_name:24s} source={source_count:6,d} | mysql={db_count:6,d}")
        if not matched:
            raise RuntimeError(f"Row count mismatch for {table_name}: {source_count} != {db_count}")

    return validation_rows


def verify_views(engine) -> None:
    """Confirm all 6 analytical views are queryable and return rows."""
    views = [
        "vw_machine_performance",
        "vw_production_efficiency",
        "vw_failure_analysis",
        "vw_maintenance_expenditure",
        "vw_downtime_analysis",
        "vw_quality_performance",
    ]
    with engine.connect() as conn:
        for view in views:
            cnt = int(conn.execute(text(f"SELECT COUNT(*) FROM {view}")).scalar_one())
            print(f"[VIEW OK] {view:30s} rows={cnt:,}")


def main() -> None:
    cfg = get_mysql_config()

    print(f"Connecting to MySQL at {cfg['host']}:{cfg['port']} as '{cfg['user']}'...")
    server_engine = build_engine(cfg, include_database=False)
    execute_sql_script(server_engine, SCHEMA_SQL_PATH)
    print(f"Schema applied successfully from {SCHEMA_SQL_PATH.name}.")

    db_engine = build_engine(cfg, include_database=True)
    load_all_tables(db_engine)

    execute_sql_script(db_engine, VIEWS_SQL_PATH)
    print(f"Analytical views applied successfully from {VIEWS_SQL_PATH.name}.")
    verify_views(db_engine)
    print("\nFactoryIQ MySQL database load and verification completed successfully.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)

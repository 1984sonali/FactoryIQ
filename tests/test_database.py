"""Tests for MySQL factoryiq database tables, row counts, and analytical views."""

from pathlib import Path
import pytest
from sqlalchemy import text

from database.load_data import TABLE_SOURCES, build_engine, get_mysql_config


ENV_PATH = Path(__file__).resolve().parents[1] / ".env"
pytestmark = pytest.mark.skipif(
    not ENV_PATH.exists(),
    reason="Local .env file not configured; skipping live MySQL integration tests.",
)


@pytest.fixture(scope="module")
def db_engine():
    cfg = get_mysql_config()
    engine = build_engine(cfg, include_database=True)
    yield engine
    engine.dispose()


def test_mysql_table_row_counts_match_csv(db_engine):
    import pandas as pd

    with db_engine.connect() as conn:
        for table_name, csv_path in TABLE_SOURCES:
            expected_rows = len(pd.read_csv(csv_path))
            actual_rows = int(
                conn.execute(text(f"SELECT COUNT(*) FROM {table_name}")).scalar_one()
            )
            assert actual_rows == expected_rows, f"Mismatch for {table_name}"


def test_mysql_views_exist_and_prevent_join_multiplication(db_engine):
    with db_engine.connect() as conn:
        view_units = int(
            conn.execute(
                text("SELECT SUM(total_actual_units) FROM vw_machine_performance")
            ).scalar_one()
        )
        raw_units = int(
            conn.execute(
                text("SELECT SUM(actual_units) FROM production_records")
            ).scalar_one()
        )
        assert view_units == raw_units

        view_maint = float(
            conn.execute(
                text("SELECT SUM(total_maint_cost_usd) FROM vw_machine_performance")
            ).scalar_one()
        )
        raw_maint = float(
            conn.execute(
                text("SELECT SUM(total_cost_usd) FROM maintenance_records")
            ).scalar_one()
        )
        assert view_maint == pytest.approx(raw_maint, abs=0.01)

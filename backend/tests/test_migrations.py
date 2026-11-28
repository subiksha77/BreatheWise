from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

from alembic.migration import MigrationContext
from alembic.operations import Operations
import pytest
from sqlalchemy import create_engine, inspect, text


BACKEND_DIR = Path(__file__).resolve().parents[1]
MIGRATION_FILE = (
    BACKEND_DIR
    / "migrations"
    / "versions"
    / "019634cac6d3_initial_breathewise_schema.py"
)


def load_initial_migration():
    spec = spec_from_file_location("breathewise_initial_migration", MIGRATION_FILE)
    migration = module_from_spec(spec)
    spec.loader.exec_module(migration)
    return migration


def test_initial_migration_preserves_existing_tables_and_adds_missing_tables():
    engine = create_engine("sqlite:///:memory:")
    try:
        with engine.begin() as connection:
            connection.execute(
                text("CREATE TABLE users (id INTEGER PRIMARY KEY, preserve_marker VARCHAR(30))")
            )
            connection.execute(
                text("INSERT INTO users (id, preserve_marker) VALUES (1, 'keep-me')")
            )

            migration = load_initial_migration()
            with Operations.context(MigrationContext.configure(connection)):
                migration.upgrade()
                with pytest.raises(NotImplementedError):
                    migration.downgrade()

            row = connection.execute(
                text("SELECT id, preserve_marker FROM users WHERE id = 1")
            ).one()
            tables = set(inspect(connection).get_table_names())
            user_columns = {
                column["name"] for column in inspect(connection).get_columns("users")
            }

        assert row == (1, "keep-me")
        assert user_columns == {"id", "preserve_marker"}
        assert {
            "users",
            "family_members",
            "user_preferences",
            "saved_locations",
            "recommendation_history",
            "chat_history",
            "pollution_alerts",
            "daily_activities",
            "impact_records",
        } <= tables
    finally:
        engine.dispose()

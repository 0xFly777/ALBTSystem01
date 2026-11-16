import sqlite3
from contextlib import closing
from pathlib import Path

from .config import DATA_FOLDERS, Settings, SettingsPatch
from .market import MARKET_MIGRATION

MIGRATIONS = (
    (
        """CREATE TABLE app_settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )""",
        """CREATE TABLE system_events (
            id INTEGER PRIMARY KEY,
            event_type TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""",
    ),
)
MIGRATIONS += (MARKET_MIGRATION,)
SCHEMA_VERSION = len(MIGRATIONS)


class Database:
    def __init__(self, data_dir: Path) -> None:
        self.data_dir = data_dir
        self.path = data_dir / "database" / "albt.sqlite3"

    def _connect(self) -> sqlite3.Connection:
        # Only initialization may create a database. Running reads must fail
        # explicitly if the database disappears.
        return sqlite3.connect(f"{self.path.as_uri()}?mode=rw", uri=True, timeout=5)

    def initialize(self) -> None:
        for directory in DATA_FOLDERS:
            (self.data_dir / directory).mkdir(parents=True, exist_ok=True)

        with closing(sqlite3.connect(self.path, timeout=5)) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            connection.execute(
                """CREATE TABLE IF NOT EXISTS migration_history (
                    version INTEGER PRIMARY KEY,
                    applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )"""
            )
            versions = [
                row[0] for row in connection.execute("SELECT version FROM migration_history ORDER BY version")
            ]
            if len(versions) > SCHEMA_VERSION or versions != list(range(1, len(versions) + 1)):
                raise RuntimeError("Unsupported SQLite migration history")

            for version, migration in enumerate(MIGRATIONS, start=1):
                if version in versions:
                    continue
                for statement in migration:
                    connection.execute(statement)
                connection.execute("INSERT INTO migration_history(version) VALUES (?)", (version,))

            connection.execute("INSERT INTO system_events(event_type) VALUES ('app_started')")

    @staticmethod
    def _read_settings(connection: sqlite3.Connection) -> Settings:
        values = connection.execute(
            "SELECT key, value FROM app_settings WHERE key IN ('language', 'ai_output_language', 'appearance')"
        )
        return Settings.model_validate(dict(values))

    def get_settings(self) -> Settings:
        with closing(self._connect()) as connection:
            return self._read_settings(connection)

    def update_settings(self, patch: SettingsPatch) -> Settings:
        changes = patch.model_dump(exclude_unset=True)
        if not changes:
            return self.get_settings()

        with closing(self._connect()) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            connection.executemany(
                """INSERT INTO app_settings(key, value) VALUES (?, ?)
                ON CONFLICT(key) DO UPDATE SET value = excluded.value""",
                changes.items(),
            )
            settings = self._read_settings(connection)
            connection.execute("INSERT INTO system_events(event_type) VALUES ('settings_updated')")
            return settings

    def migration_version(self) -> int:
        with closing(self._connect()) as connection:
            current_version = connection.execute("SELECT MAX(version) FROM migration_history").fetchone()[0]
            if current_version != SCHEMA_VERSION:
                raise sqlite3.DatabaseError("SQLite schema version mismatch")
            connection.execute("SELECT key FROM app_settings LIMIT 1").fetchone()
            connection.execute("SELECT id FROM system_events LIMIT 1").fetchone()
            connection.execute("SELECT symbol FROM market_candles LIMIT 1").fetchone()
            return current_version

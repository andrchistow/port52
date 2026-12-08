from pathlib import Path

from db.connection import connect

MIGRATIONS_DIR = Path(__file__).resolve().parent / "migrations"


def applied_versions(connection) -> set[str]:
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version TEXT PRIMARY KEY,
            applied_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
        )
        """
    )
    connection.commit()
    return {row["version"] for row in connection.execute("SELECT version FROM schema_migrations")}


def init_db() -> None:
    connection = connect()
    try:
        done = applied_versions(connection)
        for path in sorted(MIGRATIONS_DIR.glob("*.sql")):
            version = path.name
            if version in done:
                continue
            connection.executescript(path.read_text(encoding="utf-8"))
            connection.execute("INSERT INTO schema_migrations(version) VALUES(?)", (version,))
            connection.commit()
    finally:
        connection.close()

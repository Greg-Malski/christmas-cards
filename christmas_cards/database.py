"""SQLite location and Alembic migrations."""

from __future__ import annotations

import os
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy.engine import URL, make_url

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def sqlite_url(path: Path) -> str:
    absolute = path.expanduser().resolve()
    return URL.create("sqlite", database=absolute.as_posix()).render_as_string(hide_password=False)


def sqlite_file(database_url: str) -> Path | None:
    parsed = make_url(database_url)
    if parsed.drivername != "sqlite" or not parsed.database or parsed.database == ":memory:":
        return None
    return Path(parsed.database)


def resolve_database_url() -> str:
    configured = os.environ.get("CARDS_DATABASE_URL")
    if configured:
        return configured
    return sqlite_url(Path.cwd() / "data" / "cards.db")


def migrate(database_url: str) -> None:
    destination = sqlite_file(database_url)
    if destination is not None:
        destination.parent.mkdir(parents=True, exist_ok=True)
    os.environ["CARDS_DATABASE_URL"] = database_url
    configuration = Config(str(PROJECT_ROOT / "alembic.ini"))
    configuration.set_main_option("script_location", str(PROJECT_ROOT / "alembic"))
    command.upgrade(configuration, "head")

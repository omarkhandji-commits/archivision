from __future__ import annotations

from logging import getLogger

from sqlalchemy import Engine, text

from app.db.base import Base


logger = getLogger(__name__)


def run_startup_database_setup(engine: Engine, auto_create_tables: bool) -> None:
    if auto_create_tables:
        Base.metadata.create_all(bind=engine)

    _apply_sqlite_compat_patches(engine)


def _apply_sqlite_compat_patches(engine: Engine) -> None:
    if engine.dialect.name != "sqlite":
        return

    with engine.begin() as connection:
        columns = {
            row[1]
            for row in connection.execute(text("PRAGMA table_info(generations)")).fetchall()
        }

        if "failure_reason" not in columns:
            logger.info("Applying SQLite compatibility patch: generations.failure_reason")
            connection.execute(
                text("ALTER TABLE generations ADD COLUMN failure_reason TEXT")
            )

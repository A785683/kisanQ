"""Safe migration entrypoint for KisanQ.

- Fresh DB: runs Alembic upgrade head.
- Existing populated DB without alembic_version: stamps baseline, then upgrades to head.
- Existing DB with alembic_version: upgrades to head.

This script is non-destructive; it does not delete data. Always take a backup before running.
"""
from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path

from alembic import command
from alembic.config import Config

from backend.app.config import settings


def _sqlite_path_from_url(url: str) -> Path | None:
    if not url.startswith("sqlite"):
        return None
    raw = url.replace("sqlite+aiosqlite:///", "").replace("sqlite:///", "")
    # handle relative sqlite paths like ./kisanq.db
    path = Path(raw)
    if not path.is_absolute():
        # kisanQ root when run from kisanQ/
        path = (Path.cwd() / path).resolve()
    return path


def _has_table(conn: sqlite3.Connection, name: str) -> bool:
    row = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone()
    return row is not None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=settings.DATABASE_URL, help="Database URL (defaults to settings.DATABASE_URL)")
    ap.add_argument("--alembic-ini", default="backend/alembic.ini")
    args = ap.parse_args()

    cfg = Config(args.alembic_ini)
    cfg.set_main_option("sqlalchemy.url", args.db)

    sqlite_path = _sqlite_path_from_url(args.db)
    if sqlite_path and sqlite_path.exists():
        conn = sqlite3.connect(str(sqlite_path))
        try:
            has_alembic = _has_table(conn, "alembic_version")
            has_core = _has_table(conn, "bookings") or _has_table(conn, "farmers") or _has_table(conn, "centres")
            if has_core and not has_alembic:
                print(f"Detected existing populated DB without alembic_version: {sqlite_path}")
                print("Stamping baseline 20261129_01_phase2a_baseline then upgrading to head...")
                command.stamp(cfg, "20261129_01_phase2a_baseline")
                command.upgrade(cfg, "head")
                print("Migration complete.")
                return 0
        finally:
            conn.close()

    print(f"Running alembic upgrade head for {args.db}")
    command.upgrade(cfg, "head")
    print("Migration complete.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

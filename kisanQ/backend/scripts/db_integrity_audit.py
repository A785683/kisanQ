"""Read-only DB integrity audit for Phase 2A.

Usage:
  python backend/scripts/db_integrity_audit.py --db sqlite:///kisanq.db
  python backend/scripts/db_integrity_audit.py --db kisanq.db
"""
from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path


def audit_sqlite(path: Path) -> dict:
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    cur = con.cursor()
    report: dict = {"db": str(path)}
    tables = [r[0] for r in cur.execute("select name from sqlite_master where type='table' order by name").fetchall()]
    report["tables"] = tables
    for t in ["centres", "slots", "farmers", "bookings", "status_events", "messages", "users", "audit_log"]:
        if t in tables:
            report[f"count_{t}"] = cur.execute(f"select count(*) from {t}").fetchone()[0]
    if "farmers" in tables:
        report["duplicate_phone_hash"] = cur.execute(
            "select phone_hash,count(*) c from farmers group by phone_hash having c>1"
        ).fetchall()
    if "slots" in tables:
        report["duplicate_slots"] = cur.execute(
            "select centre_id,date,start_time,count(*) c from slots group by centre_id,date,start_time having c>1"
        ).fetchall()
    if "bookings" in tables and "slots" in tables:
        report["active_bookings_past_slots"] = cur.execute(
            """
            select count(*) from bookings b join slots s on b.slot_id=s.id
            where b.status != 'CANCELLED' and s.date < date('now')
            """
        ).fetchone()[0]
    con.close()
    return report


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", required=True, help="SQLite DB path or sqlite:///path")
    args = ap.parse_args()
    db = args.db.replace("sqlite+aiosqlite:///", "").replace("sqlite:///", "")
    path = Path(db)
    if not path.is_absolute():
        path = (Path.cwd() / path).resolve()
    if not path.exists():
        print(f"DB not found: {path}")
        return 2
    report = audit_sqlite(path)
    for k, v in report.items():
        print(f"{k}: {v}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

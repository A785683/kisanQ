"""Dry-run report for test-pollution records in KisanQ SQLite DB.

NO DELETIONS ARE PERFORMED. This script is read-only.
"""
from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="kisanq.db")
    args = ap.parse_args()
    db_path = Path(args.db)
    if not db_path.is_absolute():
        db_path = (Path.cwd() / db_path).resolve()
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    cur = con.cursor()

    centres = cur.execute(
        "select id,code,name_en from centres where code like 'KQ-TEST-CONC-%' order by id"
    ).fetchall()
    centre_ids = [r[0] for r in centres]
    print(f"db: {db_path}")
    print(f"test_centres: {len(centres)}")
    for c in centres:
        print(f" - {c}")

    if not centre_ids:
        print("No test-pollution centres found. No action required.")
        return 0

    q_marks = ",".join(["?"] * len(centre_ids))
    slots = cur.execute(f"select count(*) from slots where centre_id in ({q_marks})", centre_ids).fetchone()[0]
    bookings = cur.execute(f"select count(*) from bookings where centre_id in ({q_marks})", centre_ids).fetchone()[0]
    booking_ids = [r[0] for r in cur.execute(f"select id from bookings where centre_id in ({q_marks})", centre_ids).fetchall()]
    status_events = 0
    if booking_ids:
        b_marks = ",".join(["?"] * len(booking_ids))
        status_events = cur.execute(f"select count(*) from status_events where booking_id in ({b_marks})", booking_ids).fetchone()[0]
    print(f"related_slots: {slots}")
    print(f"related_bookings: {bookings}")
    print(f"related_status_events: {status_events}")
    print("DRY RUN ONLY. No rows deleted. Obtain explicit approval before any cleanup.")
    con.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

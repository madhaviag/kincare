"""
tracker.py — SQLite-based adherence tracking.
Stores daily medication records and marks when each slot is taken.
"""

import sqlite3
from datetime import date, datetime
from kincare.config import DB_PATH


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create tables if they don't exist."""
    with get_conn() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS daily_records (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                record_date TEXT NOT NULL,
                slot        TEXT NOT NULL,
                med_id      TEXT NOT NULL,
                med_name    TEXT NOT NULL,
                taken       INTEGER DEFAULT 0,
                taken_at    TEXT,
                UNIQUE(record_date, slot, med_id)
            );

            CREATE TABLE IF NOT EXISTS refill_log (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                med_id      TEXT NOT NULL,
                med_name    TEXT NOT NULL,
                alerted_on  TEXT NOT NULL,
                days_left   INTEGER NOT NULL
            );
        """)


def create_daily_records(schedule: dict, for_date: date = None):
    """
    Insert today's expected medications per slot.
    Skips if records already exist for that date.
    """
    target = (for_date or date.today()).isoformat()
    with get_conn() as conn:
        for slot, meds in schedule.items():
            for med in meds:
                conn.execute("""
                    INSERT OR IGNORE INTO daily_records
                        (record_date, slot, med_id, med_name)
                    VALUES (?, ?, ?, ?)
                """, (target, slot, med["id"], med["name"]))


def mark_slot_taken(slot: str, for_date: date = None) -> int:
    """Mark all medications in a slot as taken. Returns number of rows updated."""
    target = (for_date or date.today()).isoformat()
    now = datetime.now().isoformat()
    with get_conn() as conn:
        cursor = conn.execute("""
            UPDATE daily_records
            SET taken = 1, taken_at = ?
            WHERE record_date = ? AND slot = ?
        """, (now, target, slot))
        return cursor.rowcount


def get_today_status(for_date: date = None) -> dict:
    """
    Returns status per slot for today:
    { "morning": { "taken": True, "meds": [...] }, "night": { "taken": False, "meds": [...] } }
    """
    target = (for_date or date.today()).isoformat()
    with get_conn() as conn:
        rows = conn.execute("""
            SELECT slot, med_name, taken
            FROM daily_records
            WHERE record_date = ?
            ORDER BY slot
        """, (target,)).fetchall()

    status = {}
    for row in rows:
        slot = row["slot"]
        if slot not in status:
            status[slot] = {"taken": bool(row["taken"]), "meds": []}
        status[slot]["meds"].append(row["med_name"])
        # slot is only "taken" if ALL meds in it are taken
        if not row["taken"]:
            status[slot]["taken"] = False

    return status


def get_untaken_slots(for_date: date = None) -> list:
    """Returns list of slot names not yet marked taken today."""
    status = get_today_status(for_date)
    return [slot for slot, info in status.items() if not info["taken"]]


def get_weekly_summary(weeks: int = 1) -> list:
    """Returns raw adherence rows for the past N weeks."""
    with get_conn() as conn:
        rows = conn.execute("""
            SELECT record_date, slot, med_name, taken, taken_at
            FROM daily_records
            WHERE record_date >= date('now', ?)
            ORDER BY record_date DESC, slot
        """, (f"-{weeks * 7} days",)).fetchall()
    return [dict(r) for r in rows]

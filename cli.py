"""
cli.py — Manual commands for testing and admin.

Usage:
  python cli.py morning       # Trigger morning job manually
  python cli.py nudge         # Trigger evening nudge manually
  python cli.py status        # Print today's adherence status
  python cli.py summary       # Print last 7 days adherence
  python cli.py init          # Initialise the database
"""

import sys
import json
from kincare.tracker import init_db, get_today_status, get_weekly_summary
from kincare.config import PRESCRIPTIONS_FILE


def cmd_morning():
    from kincare.scheduler import morning_job
    morning_job()


def cmd_nudge():
    from kincare.scheduler import evening_job
    evening_job()


def cmd_status():
    status = get_today_status()
    if not status:
        print("No records for today. Run 'morning' first.")
        return
    for slot, info in status.items():
        icon = "✅" if info["taken"] else "⬜"
        meds = ", ".join(info["meds"])
        print(f"{icon} {slot.upper():10} {meds}")


def cmd_summary():
    rows = get_weekly_summary(weeks=1)
    if not rows:
        print("No adherence data for the past week.")
        return
    for row in rows:
        icon = "✅" if row["taken"] else "❌"
        print(f"{icon} {row['record_date']}  {row['slot']:10} {row['med_name']}")


def cmd_init():
    init_db()
    print("Database initialised.")


COMMANDS = {
    "morning": cmd_morning,
    "nudge": cmd_nudge,
    "status": cmd_status,
    "summary": cmd_summary,
    "init": cmd_init,
}

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else None
    if cmd not in COMMANDS:
        print(__doc__)
        sys.exit(1)
    COMMANDS[cmd]()

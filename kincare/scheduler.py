"""
scheduler.py — Runs background cron jobs:
  07:00 — Parse prescriptions, send morning WhatsApp, create daily DB records
  21:00 — Check untaken slots, send nudge if needed
"""

import json
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
import pytz

from kincare.config import (
    PRESCRIPTIONS_FILE,
    MORNING_SEND_TIME,
    EVENING_NUDGE_TIME,
)
from kincare.parser import parse_instructions
from kincare.refill import get_refill_alerts
from kincare.tracker import create_daily_records, get_untaken_slots
from kincare.notifier import send_morning_message, send_evening_nudge


def load_prescriptions() -> dict:
    with open(PRESCRIPTIONS_FILE, "r") as f:
        return json.load(f)


def morning_job():
    """7am — Generate schedule, log to DB, send WhatsApp."""
    print("[KinCare] Running morning job...")
    data = load_prescriptions()
    timezone = data["patient"].get("timezone", "UTC")

    schedule = parse_instructions(data["medications"])
    refill_alerts = get_refill_alerts(data["medications"])

    create_daily_records(schedule)
    send_morning_message(schedule, refill_alerts)

    print(f"[KinCare] Morning job complete. Refill alerts: {len(refill_alerts)}")


def evening_job():
    """9pm — Check for untaken slots, send nudge."""
    print("[KinCare] Running evening nudge check...")
    untaken = get_untaken_slots()

    if untaken:
        send_evening_nudge(untaken)
        print(f"[KinCare] Nudge sent for slots: {untaken}")
    else:
        print("[KinCare] All slots taken — no nudge needed.")


def build_scheduler(timezone: str = "Australia/Melbourne") -> BackgroundScheduler:
    tz = pytz.timezone(timezone)
    scheduler = BackgroundScheduler(timezone=tz)

    morning_hour, morning_min = MORNING_SEND_TIME.split(":")
    evening_hour, evening_min = EVENING_NUDGE_TIME.split(":")

    scheduler.add_job(
        morning_job,
        CronTrigger(hour=int(morning_hour), minute=int(morning_min), timezone=tz),
        id="morning_message",
        replace_existing=True,
    )

    scheduler.add_job(
        evening_job,
        CronTrigger(hour=int(evening_hour), minute=int(evening_min), timezone=tz),
        id="evening_nudge",
        replace_existing=True,
    )

    return scheduler

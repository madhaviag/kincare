"""
refill.py — Calculates days remaining for each medication and flags
those approaching the refill threshold.
"""

from datetime import date, timedelta
from kincare.config import REFILL_WARNING_DAYS


def days_remaining(last_filled: str, days_supply: int) -> int:
    """Calculate how many days of medication remain."""
    filled_date = date.fromisoformat(last_filled)
    expiry_date = filled_date + timedelta(days=days_supply)
    remaining = (expiry_date - date.today()).days
    return max(remaining, 0)


def get_refill_alerts(medications: list) -> list:
    """
    Returns list of medications needing a refill soon.
    Each item: { name, days_left }
    """
    alerts = []
    for med in medications:
        remaining = days_remaining(med["last_filled"], med["days_supply"])
        if remaining <= REFILL_WARNING_DAYS:
            alerts.append({
                "name": med["name"],
                "dose": med["dose"],
                "days_left": remaining,
            })
    return sorted(alerts, key=lambda x: x["days_left"])

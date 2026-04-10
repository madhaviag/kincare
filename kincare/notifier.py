"""
notifier.py — Sends WhatsApp messages via Meta Cloud API (no Twilio).

TWO MODES:

1. FREE TIER (recommended for personal use):
   Mum texts "ready" → webhook fires → service window opens →
   all messages back today are completely free.
   Uses send_free_message() — plain text, no template approval needed.

2. PAID UTILITY TEMPLATE (for scheduled push at 7am):
   Business-initiated. Requires a pre-approved template in Meta Business Manager.
   Uses send_template_message() — ~$0.01/message for Australia.
   Template name: kincare_morning_reminder (register in Meta Business Manager)

The free tier design is recommended. Total daily cost: $0.
"""

import requests
from kincare.config import (
    META_ACCESS_TOKEN,
    META_PHONE_NUMBER_ID,
    RECIPIENT_PHONE,
    APP_BASE_URL,
)
from kincare.parser import SLOT_MAP

GRAPH_API_URL = f"https://graph.facebook.com/v21.0/{META_PHONE_NUMBER_ID}/messages"
HEADERS = {
    "Authorization": f"Bearer {META_ACCESS_TOKEN}",
    "Content-Type": "application/json",
}


# ─── Core sender ─────────────────────────────────────────────────────────────

def _send(payload: dict):
    """POST a message payload to the Meta Graph API."""
    response = requests.post(GRAPH_API_URL, headers=HEADERS, json=payload)
    result = response.json()
    if response.status_code != 200:
        print(f"[KinCare] Meta API error: {result}")
    else:
        print(f"[KinCare] Message sent. ID: {result.get('messages', [{}])[0].get('id')}")
    return result


def send_free_message(body: str):
    """
    Send a plain text message — FREE within a 24h service window.
    Only works after mum has messaged you first (webhook trigger).
    """
    payload = {
        "messaging_product": "whatsapp",
        "to": RECIPIENT_PHONE,
        "type": "text",
        "text": {"body": body},
    }
    return _send(payload)


def send_template_message(template_name: str, language: str = "en", components: list = None):
    """
    Send a pre-approved template message — works any time, costs ~$0.01 (Australia).
    Register templates at: business.facebook.com → WhatsApp Manager → Message Templates
    """
    payload = {
        "messaging_product": "whatsapp",
        "to": RECIPIENT_PHONE,
        "type": "template",
        "template": {
            "name": template_name,
            "language": {"code": language},
        },
    }
    if components:
        payload["template"]["components"] = components
    return _send(payload)


# ─── Message formatters ───────────────────────────────────────────────────────

def _format_slot_line(slot: str, meds: list) -> str:
    if not meds:
        return ""
    meta = SLOT_MAP.get(slot, {"emoji": "💊", "label": slot.title(), "hint": ""})
    med_names = ", ".join(f"{m['name']} {m['dose']}" for m in meds)
    hint = f" ({meta['hint']})" if meta["hint"] else ""
    return f"{meta['emoji']} *{meta['label']}*{hint}\n{med_names}"


def _format_refill_alerts(alerts: list) -> str:
    if not alerts:
        return ""
    lines = []
    for alert in alerts:
        days = alert["days_left"]
        urgency = "today ‼️" if days == 0 else f"in {days} day{'s' if days != 1 else ''}"
        lines.append(f"⚠️ *{alert['name']} {alert['dose']}* — refill needed {urgency}")
    return "\n".join(lines)


# ─── Morning message ──────────────────────────────────────────────────────────

def send_morning_message(schedule: dict, refill_alerts: list, free_mode: bool = True):
    """
    Send the daily morning medication message.

    free_mode=True  → plain text (free, requires open service window)
    free_mode=False → utility template (paid, works any time)
    """
    slot_lines = [
        _format_slot_line(slot, meds)
        for slot, meds in schedule.items()
        if meds
    ]
    slots_text = "\n\n".join(filter(None, slot_lines))
    refill_text = _format_refill_alerts(refill_alerts)
    confirmation_url = f"{APP_BASE_URL}/today"

    if free_mode:
        body = f"Good morning Mum 🌸\n\n*Today's medications:*\n\n{slots_text}"
        if refill_text:
            body += f"\n\n{refill_text}"
        body += f"\n\n👉 Tap to mark as taken:\n{confirmation_url}\n\nTake care 💛"
        send_free_message(body)
    else:
        # Paid template — register "kincare_morning_reminder" in Meta Business Manager
        # Template body: "Good morning Mum! Your medications are ready. Tap here: {{1}}"
        send_template_message(
            template_name="kincare_morning_reminder",
            components=[{
                "type": "body",
                "parameters": [{"type": "text", "text": confirmation_url}],
            }]
        )


# ─── Evening nudge ────────────────────────────────────────────────────────────

def send_evening_nudge(untaken_slots: list, free_mode: bool = True):
    """Send a gentle nudge for untaken slots."""
    if not untaken_slots:
        return

    slot_labels = ", ".join(
        SLOT_MAP.get(s, {"label": s.title()})["label"]
        for s in untaken_slots
    )
    confirmation_url = f"{APP_BASE_URL}/today"

    if free_mode:
        body = (
            f"Good evening Mum 🌙\n\n"
            f"Just a gentle reminder — your *{slot_labels}* "
            f"medication{'s' if len(untaken_slots) > 1 else ''} "
            f"haven't been marked yet.\n\n"
            f"👉 {confirmation_url}\n\nSleep well 💛"
        )
        send_free_message(body)
    else:
        send_template_message(
            template_name="kincare_evening_nudge",
            components=[{
                "type": "body",
                "parameters": [{"type": "text", "text": slot_labels}],
            }]
        )

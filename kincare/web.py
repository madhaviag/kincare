"""
web.py — Flask app serving the one-tap medication confirmation page.
URL: /today  — always shows today's schedule with take/done buttons.
"""

from flask import Flask, render_template_string, redirect, url_for, jsonify, request
from datetime import date
import json
from kincare.tracker import get_today_status, mark_slot_taken, create_daily_records
from kincare.parser import SLOT_MAP, parse_instructions
from kincare.refill import get_refill_alerts
from kincare.notifier import send_morning_message
from kincare.config import SECRET_KEY, META_WEBHOOK_VERIFY_TOKEN, PRESCRIPTIONS_FILE

app = Flask(__name__)
app.secret_key = SECRET_KEY

SLOT_ORDER = ["morning", "midday", "evening", "night"]

PAGE_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1">
  <title>KinCare — Today's Medications</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }

    body {
      font-family: -apple-system, 'Helvetica Neue', sans-serif;
      background: #f0f4f8;
      min-height: 100vh;
      display: flex;
      flex-direction: column;
      align-items: center;
      padding: 24px 16px 40px;
    }

    .header {
      text-align: center;
      margin-bottom: 28px;
    }
    .greeting {
      font-size: 26px;
      font-weight: 700;
      color: #1a1a2e;
      margin-bottom: 4px;
    }
    .date-label {
      font-size: 14px;
      color: #888;
      letter-spacing: 0.3px;
    }

    .slot-card {
      background: white;
      border-radius: 20px;
      padding: 20px;
      width: 100%;
      max-width: 400px;
      margin-bottom: 16px;
      box-shadow: 0 2px 12px rgba(0,0,0,0.07);
      transition: transform 0.15s ease;
    }

    .slot-header {
      display: flex;
      align-items: center;
      gap: 10px;
      margin-bottom: 14px;
    }
    .slot-emoji { font-size: 24px; }
    .slot-label {
      font-size: 18px;
      font-weight: 700;
      color: #1a1a2e;
    }
    .slot-hint {
      font-size: 12px;
      color: #aaa;
      margin-top: 1px;
    }

    .med-list {
      list-style: none;
      margin-bottom: 16px;
    }
    .med-item {
      display: flex;
      align-items: center;
      gap: 8px;
      font-size: 15px;
      color: #333;
      padding: 5px 0;
      border-bottom: 1px solid #f5f5f5;
    }
    .med-item:last-child { border-bottom: none; }
    .med-dot {
      width: 8px; height: 8px;
      border-radius: 50%;
      background: #25d366;
      flex-shrink: 0;
    }

    .take-btn {
      display: block;
      width: 100%;
      padding: 16px;
      border: none;
      border-radius: 14px;
      font-size: 17px;
      font-weight: 700;
      cursor: pointer;
      transition: all 0.2s ease;
      text-align: center;
      text-decoration: none;
    }

    .take-btn.pending {
      background: #25d366;
      color: white;
      box-shadow: 0 4px 16px rgba(37, 211, 102, 0.35);
    }
    .take-btn.pending:active {
      transform: scale(0.97);
      box-shadow: none;
    }

    .take-btn.done {
      background: #f0faf4;
      color: #25d366;
      border: 2px solid #c8efd8;
      cursor: default;
    }

    .slot-card.is-done {
      opacity: 0.7;
    }

    .all-done-banner {
      text-align: center;
      margin-top: 12px;
      padding: 20px;
      background: white;
      border-radius: 20px;
      max-width: 400px;
      width: 100%;
      box-shadow: 0 2px 12px rgba(0,0,0,0.07);
    }
    .all-done-banner h2 { font-size: 22px; color: #1a1a2e; margin-bottom: 6px; }
    .all-done-banner p  { font-size: 14px; color: #888; }

    .footer {
      margin-top: 32px;
      text-align: center;
      font-size: 13px;
      color: #bbb;
    }
    .footer span { color: #25d366; font-weight: 600; }
  </style>
</head>
<body>

  <div class="header">
    <div class="greeting">Good {{ time_of_day }}, Mum 🌸</div>
    <div class="date-label">{{ today_label }}</div>
  </div>

  {% set all_done = true %}
  {% for slot in slot_order %}
    {% if slot in status and status[slot].meds %}
      {% set info = status[slot] %}
      {% set meta = slot_meta[slot] %}
      {% if not info.taken %}{% set all_done = false %}{% endif %}

      <div class="slot-card {% if info.taken %}is-done{% endif %}">
        <div class="slot-header">
          <span class="slot-emoji">{{ meta.emoji }}</span>
          <div>
            <div class="slot-label">{{ meta.label }}</div>
            {% if meta.hint %}<div class="slot-hint">{{ meta.hint }}</div>{% endif %}
          </div>
        </div>

        <ul class="med-list">
          {% for med in info.meds %}
          <li class="med-item">
            <span class="med-dot"></span>
            {{ med }}
          </li>
          {% endfor %}
        </ul>

        {% if info.taken %}
          <div class="take-btn done">✅ Taken</div>
        {% else %}
          <a href="/mark/{{ slot }}" class="take-btn pending">✅ Mark as Taken</a>
        {% endif %}
      </div>
    {% endif %}
  {% endfor %}

  {% if all_done %}
  <div class="all-done-banner">
    <h2>All done for today 🎉</h2>
    <p>Great job, Mum. Tomorrow's reminder arrives at 7am.</p>
  </div>
  {% endif %}

  <div class="footer">Powered by <span>KinCare</span> — made with love 💛</div>

</body>
</html>
"""


@app.route("/today")
def today():
    from datetime import datetime
    status = get_today_status()
    hour = datetime.now().hour
    if hour < 12:
        time_of_day = "morning"
    elif hour < 17:
        time_of_day = "afternoon"
    else:
        time_of_day = "evening"

    today_label = date.today().strftime("%A, %-d %B %Y")

    return render_template_string(
        PAGE_HTML,
        status=status,
        slot_order=SLOT_ORDER,
        slot_meta=SLOT_MAP,
        time_of_day=time_of_day,
        today_label=today_label,
    )


@app.route("/mark/<slot>")
def mark_taken(slot: str):
    if slot in SLOT_MAP:
        mark_slot_taken(slot)
    return redirect(url_for("today"))


@app.route("/api/status")
def api_status():
    """JSON endpoint for status — useful for monitoring."""
    return jsonify(get_today_status())


@app.route("/")
def index():
    return redirect(url_for("today"))


# ─── Meta Webhook ─────────────────────────────────────────────────────────────
# These two routes handle the free-tier flow:
# 1. GET /webhook  — Meta calls this once to verify your endpoint during setup
# 2. POST /webhook — Meta calls this every time mum sends a message
#
# When mum texts anything (e.g. "ready", "good morning"), the POST fires,
# which opens a 24h service window and triggers the morning message for free.

TRIGGER_WORDS = {"ready", "hi", "hello", "meds", "morning", "good morning", "yes", "ok"}


@app.route("/webhook", methods=["GET"])
def webhook_verify():
    """
    Meta calls this once during webhook setup to verify the endpoint.
    Set Verify Token in Meta Dashboard to match META_WEBHOOK_VERIFY_TOKEN in .env
    """
    mode = request.args.get("hub.mode")
    token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")

    if mode == "subscribe" and token == META_WEBHOOK_VERIFY_TOKEN:
        print("[KinCare] Webhook verified by Meta.")
        return challenge, 200

    return "Forbidden", 403


@app.route("/webhook", methods=["POST"])
def webhook_receive():
    """
    Receives inbound WhatsApp messages from Meta.
    Any message from mum triggers the morning schedule (free service window).
    """
    data = request.get_json(silent=True) or {}

    try:
        entry = data["entry"][0]
        changes = entry["changes"][0]["value"]
        message = changes["messages"][0]
        sender = message["from"]          # sender's phone number
        msg_type = message.get("type", "")

        # Extract text regardless of message type
        text = ""
        if msg_type == "text":
            text = message["text"]["body"].strip().lower()

        print(f"[KinCare] Inbound from {sender}: '{text}'")

        # Trigger morning schedule — service window is now open, all replies free
        _trigger_morning_for_free()

    except (KeyError, IndexError) as e:
        print(f"[KinCare] Webhook parse error: {e}")

    # Always return 200 to Meta — otherwise it retries
    return jsonify({"status": "ok"}), 200


def _trigger_morning_for_free():
    """
    Called when mum's inbound message opens the 24h service window.
    Parses prescriptions, creates DB records, sends morning message as free text.
    """
    with open(PRESCRIPTIONS_FILE, "r") as f:
        data = json.load(f)

    medications = data["medications"]
    schedule = parse_instructions(medications)
    refill_alerts = get_refill_alerts(medications)

    create_daily_records(schedule)
    send_morning_message(schedule, refill_alerts, free_mode=True)
    print("[KinCare] Free morning message triggered by inbound.")

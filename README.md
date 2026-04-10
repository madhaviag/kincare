# KinCare 💛

A Claude Code-powered medication reminder and adherence tracker — built for the people you love.

KinCare sends a daily WhatsApp message with today's medication schedule and a one-tap confirmation link. No app to install. No login. Just tap ✅ when done.

---

## What it does

- **7:00am** — Sends a WhatsApp message with today's medications grouped by time slot
- **One-tap confirmation** — A simple mobile web page lets her mark each slot as taken
- **9:00pm nudge** — If a slot hasn't been marked, sends a gentle reminder
- **Refill alerts** — Flags medications running low (configurable threshold, default 7 days)
- **Adherence log** — Stores every day's records in SQLite so you can check patterns weekly

---

## How it works

```
prescriptions.json
      │
      ▼
Claude (parses natural language instructions → structured schedule)
      │
      ▼
Morning cron (07:00 AEST)
      │
      ├─▶ SQLite (creates today's records)
      └─▶ Twilio WhatsApp API (sends message with link)
                                        │
                                        ▼
                              meds.yourdomain.com/today
                              (one-tap confirmation page)
                                        │
                                        ▼
                              Evening cron (21:00 AEST)
                              (nudge if any slot untaken)
```

---

## Project structure

```
kincare/
├── run.py                      # Entry point — starts Flask + scheduler
├── cli.py                      # Manual commands for testing
├── requirements.txt
├── .env.example
├── data/
│   └── prescriptions.json      # Your medication source of truth
└── kincare/
    ├── config.py               # All settings from .env
    ├── parser.py               # Claude-powered instruction parser
    ├── refill.py               # Refill date calculator
    ├── tracker.py              # SQLite adherence tracker
    ├── notifier.py             # Twilio WhatsApp sender
    ├── scheduler.py            # APScheduler cron jobs
    └── web.py                  # Flask one-tap confirmation page
```

---

## Setup

### 1. Clone and install

```bash
git clone https://github.com/yourusername/kincare.git
cd kincare
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
```

Fill in your `.env`:

| Variable | Where to get it |
|---|---|
| `ANTHROPIC_API_KEY` | [platform.claude.com](https://platform.claude.com) |
| `TWILIO_ACCOUNT_SID` | [twilio.com/console](https://twilio.com/console) |
| `TWILIO_AUTH_TOKEN` | Twilio console |
| `TWILIO_WHATSAPP_FROM` | Twilio WhatsApp sandbox number |
| `RECIPIENT_WHATSAPP` | Your mum's number e.g. `whatsapp:+61400000000` |
| `APP_BASE_URL` | Your deployed URL e.g. `https://meds.yourdomain.com` |

### 3. Edit prescriptions

Update `data/prescriptions.json` with the actual medications. Claude handles the natural language — just write instructions the way the prescription label reads:

```json
{
  "instructions": "take with food, morning and night"
}
```

### 4. Initialise and run

```bash
# Initialise the database
python cli.py init

# Test the morning job manually
python cli.py morning

# Check today's status
python cli.py status

# Start the full app (scheduler + web server)
python run.py
```

---

## Deploying

The easiest zero-cost option is [Railway](https://railway.app) or [Render](https://render.com):

1. Push to GitHub
2. Connect to Railway/Render
3. Add your environment variables in the dashboard
4. Deploy — it stays always-on on the free tier

The confirmation URL (`meds.yourdomain.com/today`) should point to your deployed app. The same link works every day — no date in the URL, no bookmarking headaches.

---

## CLI commands

```bash
python cli.py init       # Initialise the database
python cli.py morning    # Trigger morning job (parse + send WhatsApp)
python cli.py nudge      # Trigger evening nudge check
python cli.py status     # Print today's slot status
python cli.py summary    # Print last 7 days adherence
```

---

## Extending KinCare

Some ideas if you want to build further:

- **Weekly email summary** — send yourself a Sunday adherence report
- **Photo confirmation** — let her send a photo of the pills as confirmation
- **Caregiver dashboard** — a simple web view showing the weekly adherence grid
- **Multiple patients** — extend `prescriptions.json` to support a list of patients

---

## Built with

- [Claude API](https://anthropic.com) — natural language prescription parsing
- [Twilio](https://twilio.com) — WhatsApp messaging
- [Flask](https://flask.palletsprojects.com) — confirmation web page
- [APScheduler](https://apscheduler.readthedocs.io) — cron jobs
- [SQLite](https://sqlite.org) — adherence tracking

---

*Built with Claude Code in a weekend. Dedicated to every person managing medications on a paper chart.*

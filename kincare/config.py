import os
from dotenv import load_dotenv

load_dotenv()

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
META_ACCESS_TOKEN = os.getenv("META_ACCESS_TOKEN")
META_PHONE_NUMBER_ID = os.getenv("META_PHONE_NUMBER_ID")
META_WABA_ID = os.getenv("META_WABA_ID")
RECIPIENT_PHONE = os.getenv("RECIPIENT_PHONE")
META_WEBHOOK_VERIFY_TOKEN = os.getenv("META_WEBHOOK_VERIFY_TOKEN", "kincare_secret")
APP_BASE_URL = os.getenv("APP_BASE_URL", "http://localhost:5000")
SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-change-in-production")
PORT = int(os.getenv("PORT", 5000))
PRESCRIPTIONS_FILE = os.getenv("PRESCRIPTIONS_FILE", "data/prescriptions.json")
DB_PATH = "data/kincare.db"

# Schedule times (24hr)
MORNING_SEND_TIME = "07:00"
EVENING_NUDGE_TIME = "21:00"

# Refill warning threshold (days)
REFILL_WARNING_DAYS = 7

"""
run.py — KinCare entry point.
Starts the Flask web server and APScheduler in the same process.
"""

import atexit
from kincare.tracker import init_db
from kincare.scheduler import build_scheduler
from kincare.web import app
from kincare.config import PORT


def main():
    # Initialise database
    init_db()
    print("[KinCare] Database initialised.")

    # Start background scheduler
    scheduler = build_scheduler(timezone="Australia/Melbourne")
    scheduler.start()
    print("[KinCare] Scheduler started. Morning job at 07:00, nudge at 21:00.")

    # Graceful shutdown
    atexit.register(lambda: scheduler.shutdown())

    # Start Flask
    print(f"[KinCare] Web app running on port {PORT}")
    print(f"[KinCare] Confirmation page: http://localhost:{PORT}/today")
    app.run(host="0.0.0.0", port=PORT, debug=False)


if __name__ == "__main__":
    main()

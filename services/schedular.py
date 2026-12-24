from smtplib import SMTPException
from apscheduler.schedulers.background import BackgroundScheduler
from models.user import User
from services.digest_service import send_weekly_digest
from services.remainder_service import send_due_reminders
def start_scheduler(app):
    def reminder_job():
        with app.app_context():
            sent = send_due_reminders()
            if sent:
                print(f"Reminders sent: {sent}", flush=True)

    def digest_job():
        with app.app_context():
            for user in User.query.all():
                try:
                    send_weekly_digest(user)
                except (SMTPException, OSError):
                    print(f"Digest failed for user {user.id}", flush=True)

    scheduler = BackgroundScheduler()
    scheduler.add_job(reminder_job, "interval", minutes=1)
    scheduler.add_job(digest_job, "cron", day_of_week="mon", hour=9)
    scheduler.start()
    print("Scheduler started", flush=True)
    return scheduler
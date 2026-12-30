from datetime import date, datetime, time, timedelta

from app import app
from models import db
from models.job_application import JobApplication, jobstatus
from models.status_history import StatusHistory
from models.user import User
from services.auth_service import AuthService

EMAIL = "analytics@example.com"
PASSWORD = "demo-pass-123"
START = date(2026, 10, 5)


def add_history(application, status, when):
    db.session.add(StatusHistory(application=application, status=status.value, changed_at=when))


with app.app_context():
    user = User.query.filter_by(email=EMAIL).first() or AuthService.register(EMAIL, PASSWORD)
    for old in JobApplication.query.filter_by(user_id=user.id).all():
        db.session.delete(old)
    db.session.commit()

    for i in range(50):
        applied = START + timedelta(days=i)
        start = datetime.combine(applied, time(10, 0))
        if applied.weekday() == 1:
            final = jobstatus.INTERVIEW
        elif i % 10 == 0:
            final = jobstatus.OFFER
        elif i % 5 == 4:
            final = jobstatus.REJECTED
        else:
            final = jobstatus.APPLIED

        application = JobApplication(
            user_id=user.id,
            company=f"Seed Company {i + 1}",
            role="Developer",
            applied_date=applied,
            status=final,
        )
        db.session.add(application)
        add_history(application, jobstatus.APPLIED, start)
        if final in (jobstatus.INTERVIEW, jobstatus.OFFER):
            add_history(application, jobstatus.INTERVIEW, start + timedelta(days=8))
        if final == jobstatus.OFFER:
            add_history(application, jobstatus.OFFER, start + timedelta(days=13))
        if final == jobstatus.REJECTED:
            add_history(application, jobstatus.REJECTED, start + timedelta(days=10))

    db.session.commit()
    print("Seeded 50 applications")
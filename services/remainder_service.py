from datetime import datetime, timedelta
from smtplib import SMTPException
from flask import render_template
from flask_mail import Message
from sqlalchemy.orm.attributes import flag_modified
from models import db
from models.job_application import JobApplication
from services.mail import mail

def send_due_reminders():
    now = datetime.now()
    due = JobApplication.query.filter(
        JobApplication.interview_at > now,
        JobApplication.interview_at <= now + timedelta(hours=24),
        JobApplication.reminder_sent_at.is_(None),
    ).all()
    sent = 0
    for application in due:
        message = Message("Interview reminder", recipients=[application.user.email])
        message.html = render_template(
            "interview_reminder.html",
            user_email=application.user.email,
            application=application,
        )
        try:
            mail.send(message)
        except (SMTPException, OSError):
            continue
        application.reminder_sent_at = now
        flag_modified(application, "updated_at")
        db.session.commit()
        sent += 1
    return sent
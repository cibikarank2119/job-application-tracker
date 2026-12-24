from datetime import datetime, timedelta
from flask import render_template
from flask_mail import Message
from models.job_application import JobApplication
from services.mail import mail

def get_weekly_updates(user_id):
    week_ago = datetime.now() - timedelta(days=7)
    return (
        JobApplication.query.filter(
            JobApplication.user_id == user_id,
            JobApplication.updated_at >= week_ago,
        )
        .order_by(JobApplication.updated_at.desc())
        .all()
    )

def send_weekly_digest(user):
    applications = get_weekly_updates(user.id)
    message = Message("Your weekly job application digest", recipients=[user.email])
    message.html = render_template(
        "weekly_digest.html", user_email=user.email, applications=applications
    )
    mail.send(message)
    return len(applications)
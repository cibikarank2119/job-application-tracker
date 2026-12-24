from datetime import datetime, timedelta
import pytest
from services.application_service import ApplicationService
from services.remainder_service import send_due_reminders

@pytest.fixture
def outbox(monkeypatch):
    messages = []
    monkeypatch.setattr("services.mail.mail.send", messages.append)
    return messages

def add_job(user, hours=None):
    job = ApplicationService.create(user_id=user.id, company="Acme", role="Developer")
    if hours is not None:
        set_interview(job, hours)
    return job

def set_interview(job, hours):
    when = datetime.now() + timedelta(hours=hours)
    ApplicationService.update(job.id, interview_at=when)

def test_digest_sends_html_email(auth_client, user, outbox):
    add_job(user)
    response = auth_client.post("/api/digest/send")
    assert response.status_code == 200
    assert response.get_json()["applications"] == 1
    assert "Acme" in outbox[0].html

def test_digest_needs_login(client):
    assert client.post("/api/digest/send").status_code == 401

def test_digest_failure_gives_502(auth_client, monkeypatch):
    def fail(message):
        raise OSError()
    monkeypatch.setattr("services.mail.mail.send", fail)
    assert auth_client.post("/api/digest/send").status_code == 502

def test_reminder_is_sent_only_once(user, outbox):
    add_job(user, hours=2)
    assert send_due_reminders() == 1
    assert send_due_reminders() == 0
    assert "Acme" in outbox[0].html

def test_no_reminder_after_24_hours(user, outbox):
    add_job(user, hours=48)
    assert send_due_reminders() == 0
    assert outbox == []

def test_new_interview_time_sends_again(user, outbox):
    job = add_job(user, hours=2)
    send_due_reminders()
    set_interview(job, 3)
    assert send_due_reminders() == 1
from datetime import date, datetime

from models import db
from models.job_application import jobstatus
from models.status_history import StatusHistory
from services.analytics_service import get_analytics
from tests.factories import ApplicationFactory, UserFactory

MONDAY = date(2026, 12, 7)
TUESDAY = date(2026, 12, 1)


def test_response_rate_and_best_weekday(app_context):
    user = UserFactory()
    ApplicationFactory(user=user, applied_date=TUESDAY, status=jobstatus.INTERVIEW)
    ApplicationFactory(user=user, applied_date=TUESDAY)
    ApplicationFactory(user=user, applied_date=MONDAY)
    ApplicationFactory(user=user, applied_date=MONDAY)
    ApplicationFactory()
    result = get_analytics(user.id)
    assert result["total_applications"] == 4
    assert result["response_rate"] == 25.0
    assert result["best_weekday"] == "Tuesday"


def test_average_days_in_status(app_context):
    application = ApplicationFactory(status=jobstatus.INTERVIEW)
    db.session.add(StatusHistory(application=application, status="applied", changed_at=datetime(2026, 12, 1)))
    db.session.add(StatusHistory(application=application, status="interview", changed_at=datetime(2026, 12, 9)))
    db.session.commit()
    result = get_analytics(application.user_id)
    assert result["avg_days_per_status"]["applied"] == 8.0
    assert result["avg_days_per_status"]["interview"] is None


def test_user_with_no_applications(app_context):
    user = UserFactory()
    result = get_analytics(user.id)
    assert result["total_applications"] == 0
    assert result["response_rate"] == 0.0
    assert result["best_weekday"] is None
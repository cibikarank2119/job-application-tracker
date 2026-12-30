from models.status_history import StatusHistory
from services.application_service import ApplicationService
from tests.factories import UserFactory


def make_application():
    user = UserFactory()
    return ApplicationService.create(user_id=user.id, company="TCS", role="Dev")


def statuses(application_id):
    rows = StatusHistory.query.filter_by(application_id=application_id).order_by(StatusHistory.id).all()
    return [row.status for row in rows]


def test_create_records_first_status(app_context):
    application = make_application()
    assert statuses(application.id) == ["applied"]


def test_status_change_is_recorded(app_context):
    application = make_application()
    ApplicationService.update(application.id, status="interview")
    assert statuses(application.id) == ["applied", "interview"]


def test_same_status_is_not_recorded_twice(app_context):
    application = make_application()
    ApplicationService.update(application.id, status="applied")
    assert statuses(application.id) == ["applied"]


def test_delete_removes_history(app_context):
    application = make_application()
    application_id = application.id
    ApplicationService.delete(application_id)
    assert statuses(application_id) == []
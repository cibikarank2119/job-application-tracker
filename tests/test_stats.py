from models.job_application import jobstatus
from services.application_service import ApplicationService
from tests.factories import ApplicationFactory, UserFactory

def test_stats_counts_by_status(app_context):
    user = UserFactory()
    ApplicationFactory(user=user,status=jobstatus.APPLIED)
    ApplicationFactory(user=user,status=jobstatus.APPLIED)
    ApplicationFactory(user=user,status=jobstatus.OFFER)
    stats = ApplicationService.stats(user.id)
    assert stats["total"] == 3
    assert stats["by_status"]["applied"] == 2
    assert stats["by_status"]["offer"] == 1
    assert stats["by_status"]["rejected"] == 0

def test_stats_ignores_other_users(app_context):
    mine = ApplicationFactory()
    ApplicationFactory()
    assert ApplicationService.stats(mine.user_id)["total"] == 1

def test_stats_for_user_with_no_applications(app_context):
    user = UserFactory()
    stats = ApplicationService.stats(user.id)
    assert stats["total"] == 0
    assert set(stats["by_status"].keys()) == {s.value for s in jobstatus}
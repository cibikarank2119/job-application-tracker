from datetime import date, timedelta
from models import db
from models.job_application import JobApplication, jobstatus
from services.csv_service import import_csv
from tests.factories import ApplicationFactory, UserFactory

def test_import_creates_new_applications(app_context):
    user = UserFactory()
    summary = import_csv(user.id, b"company,role,status\nTCS,Dev,offer\nZoho,QA,\n")
    assert summary["created"] == 2
    assert summary["skipped"] == 0
    tcs = JobApplication.query.filter_by(company="TCS").one()
    assert tcs.status == jobstatus.OFFER

def test_import_updates_existing_row_by_id(app_context):
    application = ApplicationFactory(company="Old", role="Dev")
    raw = f"id,company\n{application.id},New\n".encode()
    summary = import_csv(application.user_id, raw)
    assert summary["updated"] == 1
    assert db.session.get(JobApplication, application.id).company == "New"

def test_bulk_status_update_with_only_id_and_status(app_context):
    user = UserFactory()
    first = ApplicationFactory(user=user)
    second = ApplicationFactory(user=user)
    raw = f"id,status\n{first.id},interview\n{second.id},offer\n".encode()
    summary = import_csv(user.id, raw)
    assert summary["updated"] == 2
    assert db.session.get(JobApplication, first.id).status == jobstatus.INTERVIEW
    assert db.session.get(JobApplication, second.id).status == jobstatus.OFFER

def test_bad_rows_are_skipped_and_good_rows_kept(app_context):
    user = UserFactory()
    raw = b"company,role,status\nTCS,Dev,offer\n,Dev,applied\nZoho,QA,banana\n"
    summary = import_csv(user.id, raw)
    assert summary["created"] == 1
    assert summary["skipped"] == 2
    assert [error["row"] for error in summary["errors"]] == [3, 4]

def test_cannot_update_another_users_application(app_context):
    other = ApplicationFactory(company="Secret")
    me = UserFactory()
    raw = f"id,company\n{other.id},Hacked\n".encode()
    summary = import_csv(me.id, raw)
    assert summary["updated"] == 0
    assert summary["skipped"] == 1
    assert db.session.get(JobApplication, other.id).company == "Secret"

def test_duplicate_row_is_skipped(app_context):
    application = ApplicationFactory(company="TCS", role="Dev")
    summary = import_csv(application.user_id, b"company,role\nTCS,Dev\n")
    assert summary["skipped"] == 1
    assert "already exists" in summary["errors"][0]["reason"]

def test_future_date_is_skipped(app_context):
    user = UserFactory()
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    raw = f"company,role,applied_date\nTCS,Dev,{tomorrow}\n".encode()
    assert import_csv(user.id, raw)["skipped"] == 1

def test_formula_prefix_is_removed_on_import(app_context):
    user = UserFactory()
    import_csv(user.id, "company,role\n'=SUM(1),Dev\n".encode())
    assert JobApplication.query.filter_by(user_id=user.id).one().company == "=SUM(1)"
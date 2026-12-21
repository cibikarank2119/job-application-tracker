from datetime import date                                  # to check dates

import pytest                                              # for pytest.raises

from models.job_application import JobApplication, jobstatus   # table and status list
from services.application_service import ApplicationService   # the thing we are testing
from services.exception import Applicationnotfound      # your spelling, given a second name
from services.exception import Duplicateapplication   # same here
from tests.factories import ApplicationFactory, UserFactory    # one-line test data


# ---------- create ----------

def test_create_uses_defaults(app_context):                # no status, no date given
    user = UserFactory()                                   # an owner
    application = ApplicationService.create(user_id=user.id, company="TCS", role="Dev")
    assert application.id is not None                      # saved
    assert application.status == jobstatus.APPLIED         # default status
    assert application.applied_date == date.today()        # default date


def test_create_with_status_text(app_context):             # status as plain text
    user = UserFactory()
    application = ApplicationService.create(user_id=user.id, company="Zoho", role="Dev", status="offer")
    assert application.status == jobstatus.OFFER           # text was turned into the enum


def test_create_with_custom_date_and_notes(app_context):   # optional fields are kept
    user = UserFactory()
    application = ApplicationService.create(
        user_id=user.id, company="Wipro", role="Dev",
        applied_date=date(2026, 1, 15), notes="Referred by a friend",
    )
    assert application.applied_date == date(2026, 1, 15)
    assert application.notes == "Referred by a friend"


def test_create_duplicate_raises(app_context):             # same user, company and role
    application = ApplicationFactory()                     # one already exists
    with pytest.raises(Duplicateapplication):
        ApplicationService.create(
            user_id=application.user_id, company=application.company, role=application.role
        )


def test_create_same_job_for_two_users_is_allowed(app_context):   # duplicates are per user
    first = ApplicationFactory(company="Infosys", role="Dev")
    other_user = UserFactory()
    second = ApplicationService.create(user_id=other_user.id, company="Infosys", role="Dev")
    assert second.id != first.id                           # two separate rows


def test_create_invalid_status_raises(app_context):        # a status that is not in the enum
    user = UserFactory()
    with pytest.raises(ValueError):
        ApplicationService.create(user_id=user.id, company="Bad", role="Dev", status="banana")


# ---------- get ----------

def test_get_existing(app_context):
    application = ApplicationFactory()
    found = ApplicationService.get(application.id)
    assert found.id == application.id


def test_get_missing_raises(app_context):
    with pytest.raises(Applicationnotfound):
        ApplicationService.get(999999)


# ---------- update ----------

def test_update_status(app_context):
    application = ApplicationFactory()
    updated = ApplicationService.update(application.id, status="interview")
    assert updated.status == jobstatus.INTERVIEW


def test_update_company_and_notes(app_context):            # several fields at once
    application = ApplicationFactory()
    updated = ApplicationService.update(application.id, company="New Co", notes="Called HR")
    assert updated.company == "New Co"
    assert updated.notes == "Called HR"


def test_update_to_duplicate_raises(app_context):         # changing a job into an existing one
    user = UserFactory()
    first = ApplicationFactory(user=user, company="A", role="Dev")
    second = ApplicationFactory(user=user, company="B", role="Dev")
    with pytest.raises(Duplicateapplication):
        ApplicationService.update(second.id, company=first.company, role=first.role)


def test_update_missing_raises(app_context):
    with pytest.raises(Applicationnotfound):
        ApplicationService.update(999999, notes="x")


def test_update_invalid_status_raises(app_context):
    application = ApplicationFactory()
    with pytest.raises(ValueError):
        ApplicationService.update(application.id, status="banana")


# ---------- delete ----------

def test_delete_removes_row(app_context):
    application = ApplicationFactory()
    ApplicationService.delete(application.id)
    assert JobApplication.query.count() == 0               # the table is empty again


def test_delete_missing_raises(app_context):
    with pytest.raises(Applicationnotfound):
        ApplicationService.delete(999999)


# ---------- list ----------

def test_list_all_filters_by_user(app_context):
    mine = ApplicationFactory()                            # one user's job
    ApplicationFactory()                                   # someone else's job
    result = ApplicationService.list_all(user_id=mine.user_id)
    assert [a.id for a in result] == [mine.id]             # only mine


def test_list_all_filters_by_status(app_context):
    user = UserFactory()
    ApplicationFactory(user=user, status=jobstatus.APPLIED)
    offer = ApplicationFactory(user=user, status=jobstatus.OFFER)
    result = ApplicationService.list_all(user_id=user.id, status="offer")
    assert [a.id for a in result] == [offer.id]


def test_list_all_invalid_status_raises(app_context):
    with pytest.raises(ValueError):
        ApplicationService.list_all(status="banana")
        
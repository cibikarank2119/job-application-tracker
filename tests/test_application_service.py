import pytest                                           # for pytest.raises (checking that an error happens)

from models.job_application import jobstatus            # the status enum
from services.application_service import ApplicationService   # the thing we are testing
from services.exception import Applicationnotfound, Duplicateapplication     # our own error


def test_create_application(user):                      # "user" is the fixture from conftest.py
    application = ApplicationService.create(            # call the service, not the model
        user_id=user.id, company="TestCorp", role="Developer"
    )
    assert application.id is not None                   # the database gave it an id
    assert application.company == "TestCorp"            # the company was saved
    assert application.status == jobstatus.APPLIED      # no status given, so it defaults to applied


def test_get_application(user):                         # create one, then fetch it
    created = ApplicationService.create(user_id=user.id, company="GetCorp", role="Tester")
    found = ApplicationService.get(created.id)          # look it up by its id
    assert found.id == created.id                       # we got the same job back
    assert found.role == "Tester"


def test_get_missing_application_raises(app_context):   # only needs the app switched on
    with pytest.raises(Applicationnotfound):            # the test passes ONLY if this error is raised
        ApplicationService.get(999999)                  # an id that does not exist

def test_create_duplicate_raises(user):                 # same company and role twice
        ApplicationService.create(user_id=user.id, company="DupCorp", role="Dev")
        with pytest.raises(Duplicateapplication):           # the second create must raise our error
          ApplicationService.create(user_id=user.id, company="DupCorp", role="Dev")


def test_create_invalid_status_raises(user):            # a status that is not in the enum
    with pytest.raises(ValueError):                     # the service raises ValueError for bad text
        ApplicationService.create(user_id=user.id, company="BadCorp", role="Dev", status="wrong")


def test_update_status(user):                           # change a status
    created = ApplicationService.create(user_id=user.id, company="UpCorp", role="Dev")
    updated = ApplicationService.update(created.id, status="interview")   # text is converted to the enum
    assert updated.status == jobstatus.INTERVIEW        # the change happened


def test_update_missing_raises(app_context):            # update an id that does not exist
    with pytest.raises(Applicationnotfound):
        ApplicationService.update(999999, notes="x")


def test_list_all_and_filter_by_status(user):           # list everything, then only one status
    ApplicationService.create(user_id=user.id, company="A", role="Dev")                       # applied
    ApplicationService.create(user_id=user.id, company="B", role="Dev", status="offer")       # offer

    all_jobs = ApplicationService.list_all(user_id=user.id)                       # this user's jobs
    offers = ApplicationService.list_all(user_id=user.id, status="offer")         # only the offers

    assert len(all_jobs) == 2                           # both jobs are listed
    assert len(offers) == 1                             # only one has the offer status
    assert offers[0].company == "B"                     # and it is the right one


def test_delete_application(user):                      # delete one, then try to fetch it
    created = ApplicationService.create(user_id=user.id, company="DelCorp", role="Dev")
    ApplicationService.delete(created.id)               # delete through the service
    with pytest.raises(Applicationnotfound):            # fetching it now must fail
        ApplicationService.get(created.id)


def test_delete_missing_raises(app_context):            # delete an id that does not exist
    with pytest.raises(Applicationnotfound):
        ApplicationService.delete(999999)
from models.job_application import jobstatus                  # the status list
from tests.factories import ApplicationFactory, UserFactory   # our factories


def test_user_factory_makes_unique_emails(app_context):    # app_context gives us a fresh database
    first = UserFactory()                                  # build and save one user
    second = UserFactory()                                 # and another
    assert first.id is not None                            # it was saved, so it has an id
    assert first.email != second.email                     # the emails differ


def test_application_factory_links_a_user(app_context):
    application = ApplicationFactory()                     # no arguments at all
    assert application.id is not None                      # saved
    assert application.user_id is not None                 # an owner was created and linked
    assert application.status == jobstatus.APPLIED         # the default status


def test_application_factory_accepts_overrides(app_context):
    application = ApplicationFactory(company="Zoho", status=jobstatus.OFFER)   # choose two values
    assert application.company == "Zoho"                                       # our value was used
    assert application.status == jobstatus.OFFER
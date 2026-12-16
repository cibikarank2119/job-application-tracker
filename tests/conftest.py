import pytest                                      # the testing tool

from app import app as flask_app                   # your Flask app, renamed to avoid a name clash
from models import db                              # the shared database object
from models.user import User                       # the user table
from models.job_application import JobApplication  # the job table

TEST_EMAIL = "pytest_user@example.com"             # the email of our temporary user


@pytest.fixture                                    # marks this as a fixture
def app_context():                                 # switches the app on for each test
    with flask_app.app_context():                  # same as app.app_context().push() in the shell
        yield                                      # the test runs here; code after it runs when the test ends


@pytest.fixture
def user(app_context):                             # needs app_context first
    old = User.query.filter_by(email=TEST_EMAIL).first()   # look for a leftover user from a crashed run
    if old:                                        # if one exists...
        JobApplication.query.filter_by(user_id=old.id).delete()   # ...delete its jobs first
        db.session.delete(old)                     # ...then the user
        db.session.commit()                        # save the cleanup

    test_user = User(email=TEST_EMAIL, password_hash="temporary")   # make a fresh test user
    db.session.add(test_user)                      # put it on the waiting list
    db.session.commit()                            # save it to Postgres

    yield test_user                                # hand the user to the test

    db.session.rollback()                          # undo anything half-done if the test failed
    JobApplication.query.filter_by(user_id=test_user.id).delete()   # delete the jobs the test created
    db.session.delete(test_user)                   # delete the test user
    db.session.commit()                            # save the cleanup
import os                                              # read and set environment variables
# This MUST run before anything imports app.py. It points the whole app at a throwaway in-memory database.
os.environ["DATABASE_URL"] = "sqlite:///:memory:"      # SQLite that lives only in RAM
import pytest                                          # the testing tool

from app import app as flask_app                       # your Flask app (now using SQLite)
from models import db                                  # the shared database object
from models.user import User                           # the user table


@pytest.fixture
def app_context():                                     # a fresh database for every test
    with flask_app.app_context():                      # switch the app on
        url = str(db.engine.url)                       # which database are we really using?
        assert url.startswith("sqlite"), f"Tests must use SQLite, not: {url}"   # safety stop: never touch Postgres
        db.create_all()                                # build all tables from the models
        yield                                          # the test runs here
        db.session.remove()                            # close the session
        db.drop_all()                                  # throw the tables away


@pytest.fixture
def user(app_context):                                 # a simple test user (factories replace this later)
    test_user = User(email="pytest_user@example.com", password_hash="temporary")   # no real password
    db.session.add(test_user)                          # put it on the waiting list
    db.session.commit()                                # save it to the SQLite database
    return test_user                                   # hand it to the test

@pytest.fixture
def client(app_context):                               # a fake browser for the tests
    return flask_app.test_client()                     # sends requests without a running server
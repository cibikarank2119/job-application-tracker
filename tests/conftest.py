import os                                              # read and set environment variables
# This MUST run before anything imports app.py. It points the whole app at a throwaway in-memory database.
os.environ["DATABASE_URL"] = "sqlite:///:memory:"      # SQLite that lives only in RAM
os.environ["JWT_SECRET_KEY"] = "test-only-key-not-a-real-secret-123456"    # fake key, only for tests
os.environ["CACHE_TYPE"] = "SimpleCache"
os.environ["ENABLE_SCHEDULER"] = "false"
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

@pytest.fixture                                                      # a reusable test helper
def auth_client(client, user):                                       # test client that is logged in
    from flask_jwt_extended import create_access_token               # makes a token
    token = create_access_token(identity=str(user.id))               # token for the test user
    client.environ_base["HTTP_AUTHORIZATION"] = f"Bearer {token}"    # send it with every request
    return client                                                    # give the test this client
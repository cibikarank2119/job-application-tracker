import factory                                              # the factory_boy library
from factory.alchemy import SQLAlchemyModelFactory          # the version that saves to a SQLAlchemy database

from models import db                                       # the shared database object
from models.user import User                                # the user table
from models.job_application import JobApplication, jobstatus   # the application table and status list


class UserFactory(SQLAlchemyModelFactory):                  # builds User rows
    class Meta:
        model = User                                        # which table this factory fills
        sqlalchemy_session = db.session                     # save through the app's database session
        sqlalchemy_session_persistence = "commit"           # commit after each creation, so ids exist

    email = factory.Sequence(lambda n: f"user{n}@example.com")   # user0@..., user1@..., always unique
    password_hash = "temporary"                             # a placeholder, not a real hash


class ApplicationFactory(SQLAlchemyModelFactory):           # builds JobApplication rows
    class Meta:
        model = JobApplication
        sqlalchemy_session = db.session
        sqlalchemy_session_persistence = "commit"

    user = factory.SubFactory(UserFactory)                  # make an owner automatically
    company = factory.Sequence(lambda n: f"Company {n}")    # Company 0, Company 1, ... (never duplicates)
    role = "Developer"                                      # a default role
    status = jobstatus.APPLIED                              # the default status
    notes = None                                            # no notes unless a test asks
from app import app  # your Flask app (CHANGE "app" if your file has another name, like main.py -> from main import app)
from models import db  # the database object
from models.user import User  # the User model, because every application needs a user
from services.application_service import ApplicationService  # the service we built
from services.exception import Applicationnotfound, Duplicateapplication  # our custom errors

with app.app_context():  # the database only works inside the app context
    user = User.query.filter_by(email="service_test@example.com").first()  # look for the test user
    if user is None:  # not found, so create one
        user = User(email="service_test@example.com", password_hash="dummy_hash")  # fake user for testing only
        db.session.add(user)  # put the user in the session
        db.session.commit()  # save the user

    try:  # try block, so cleanup always runs at the end
        created = ApplicationService.create(user.id, "Google", "Python Developer", status="applied", notes="first note")  # CREATE
        app_id = created.id  # remember the id
        print("create OK, id =", app_id)  # show result

        found = ApplicationService.get(app_id)  # GET
        print("get OK:", found.company, "-", found.role, "-", found.status.value)  # show result

        updated = ApplicationService.update(app_id, status="interview", notes="changed note")  # UPDATE
        print("update OK, new status =", updated.status.value)  # show result

        items = ApplicationService.list_all(user_id=user.id)  # LIST
        print("list OK, count =", len(items))  # show result

        try:  # test the DuplicateApplication error
            ApplicationService.create(user.id, "Google", "Python Developer")  # same company + role again
            print("duplicate test FAILED (no error raised)")  # this line should never print
        except Duplicateapplication as error:  # the expected error
            print("DuplicateApplication OK:", error)  # show the error message

        ApplicationService.delete(app_id)  # DELETE
        print("delete OK")  # show result

        try:  # test the ApplicationNotFound error
            ApplicationService.get(app_id)  # the row was deleted, so this must fail
            print("not found test FAILED (no error raised)")  # this line should never print
        except Applicationnotfound as error:  # the expected error
            print("ApplicationNotFound OK:", error)  # show the error message

    finally:  # cleanup: runs even if something above failed
        db.session.rollback()  # clear any half-done work
        for leftover in ApplicationService.list_all(user_id=user.id):  # find test applications left behind
            db.session.delete(leftover)  # remove each one
        db.session.delete(user)  # remove the test user
        db.session.commit()  # save the cleanup
        print("cleanup done")  # show result
from models import db  # the database object from your models package
from models.job_application import JobApplication, jobstatus  # CHANGE "job_application" to your model file name (see note below)
from services.exception import Applicationnotfound, Duplicateapplication  # our 2 custom errors
from services.logger import get_logger  # our logger function

logger = get_logger()  # create one logger for this whole file


class ApplicationService:  # the "chef": all the logic lives here

    @staticmethod
    def _to_status(status):  # helper: change text like "offer" into jobstatus.OFFER
        if status is None:  # no status given
            return jobstatus.APPLIED  # use the default status
        if isinstance(status, jobstatus):  # already the correct type
            return status  # nothing to change
        return jobstatus(str(status).lower())  # "OFFER" or "offer" -> jobstatus.OFFER (wrong text gives ValueError)

    @staticmethod
    def _find_duplicate(user_id, company, role, ignore_id=None):  # helper: look for same company + role for same user
        query = JobApplication.query.filter_by(  # start a database search
            user_id=user_id, company=company, role=role  # match all 3 values
        )
        if ignore_id is not None:  # when updating, skip the application itself
            query = query.filter(JobApplication.id != ignore_id)  # exclude its own id
        return query.first()  # return the first match, or None

    @staticmethod
    def create(user_id, company, role, status=None, applied_date=None, notes=None):  # CREATE
        if ApplicationService._find_duplicate(user_id, company, role):  # same company + role already saved?
            logger.warning("Duplicate application: %s - %s", company, role)  # write a warning log
            raise Duplicateapplication(company, role)  # stop and raise our error

        application = JobApplication(  # build a new row (not saved yet)
            user_id=user_id,
            company=company,
            role=role,
            status=ApplicationService._to_status(status),  # convert status text to enum
            notes=notes,
        )
        if applied_date is not None:  # only set the date if the user gave one
            application.applied_date = applied_date  # otherwise the model uses today's date

        db.session.add(application)  # put the new row in the session
        db.session.commit()  # save it to the database
        logger.info("Application created: id=%s", application.id)  # write an info log
        return application  # give the saved row back to the route

    @staticmethod
    def get(application_id):  # GET one application
        application = db.session.get(JobApplication, application_id)  # search by primary key
        if application is None:  # not found
            logger.warning("Application not found: id=%s", application_id)  # write a warning log
            raise Applicationnotfound(application_id)  # raise our error
        return application  # give the row back

    @staticmethod
    def update(application_id, **data):  # UPDATE: data holds the fields to change
        application = ApplicationService.get(application_id)  # find it (raises error if missing)

        new_company = data.get("company", application.company)  # new company, or keep the old one
        new_role = data.get("role", application.role)  # new role, or keep the old one
        if ApplicationService._find_duplicate(  # check the new values do not clash with another row
            application.user_id, new_company, new_role, ignore_id=application.id
        ):
            logger.warning("Duplicate on update: id=%s", application_id)  # write a warning log
            raise Duplicateapplication(new_company, new_role)  # stop and raise our error

        for field in ("company", "role", "applied_date", "notes"):  # simple fields we allow to change
            if field in data:  # only change what was sent
                setattr(application, field, data[field])  # same as application.company = value
        if "status" in data:  # status needs the enum conversion
            application.status = ApplicationService._to_status(data["status"])  # convert and set

        db.session.commit()  # save the changes
        logger.info("Application updated: id=%s", application_id)  # write an info log
        return application  # give the updated row back

    @staticmethod
    def delete(application_id):  # DELETE
        application = ApplicationService.get(application_id)  # find it (raises error if missing)
        db.session.delete(application)  # mark the row for deletion
        db.session.commit()  # delete it from the database
        logger.info("Application deleted: id=%s", application_id)  # write an info log

    @staticmethod
    def list_all(user_id=None, status=None):  # LIST (named list_all so it does not clash with Python's list)
        query = JobApplication.query  # start with all rows
        if user_id is not None:  # filter by user if given
            query = query.filter_by(user_id=user_id)  # only this user's rows
        if status is not None:  # filter by status if given
            query = query.filter_by(status=ApplicationService._to_status(status))  # only this status
        applications = query.all()  # run the search and get a list
        logger.info("Listed %s applications", len(applications))  # write an info log
        return applications  # give the list back
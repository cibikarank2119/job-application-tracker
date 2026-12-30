from models import db  # the database object from your models package
from models.job_application import JobApplication, jobstatus  # CHANGE "job_application" to your model file name (see note below)
from services.exception import Applicationnotfound, Duplicateapplication  # our 2 custom errors
from services.logger import get_logger  # our logger function
from services.resume_services import ResumeService     # file saving, reading and deleting
from sqlalchemy import func 
from models.status_history import StatusHistory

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
        db.session.add(StatusHistory(application=application, status=application.status.value))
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
    def update(application_id, **data):
        application = ApplicationService.get(application_id)

        new_company = data.get("company", application.company)
        new_role = data.get("role", application.role)
        if ApplicationService._find_duplicate(
            application.user_id, new_company, new_role, ignore_id=application.id
        ):
            logger.warning("Duplicate on update: id=%s", application_id)
            raise Duplicateapplication(new_company, new_role)

        for field in ("company", "role", "applied_date", "notes"):
            if field in data:
                setattr(application, field, data[field])
        if "status" in data:
            new_status = ApplicationService._to_status(data["status"])
            if new_status != application.status:
                db.session.add(StatusHistory(application=application, status=new_status.value))
            application.status = new_status
        if "interview_at" in data and data["interview_at"] != application.interview_at:
            application.interview_at = data["interview_at"]
            application.reminder_sent_at = None

        db.session.commit()
        logger.info("Application updated: id=%s", application_id)
        return application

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


    @staticmethod
    def upload_resume(application_id, file):               # one call does the whole upload
        application = ApplicationService.get(application_id)   # step 1: raises not-found before any file is saved
        stored_name = ResumeService.save_resume(file)          # step 2: check the PDF and save it
        old_file = application.resume_filename                 # remember the old resume, if any
        try:
            skills = ResumeService.read_skills(stored_name)    # step 3: find skill words in the PDF
            application.resume_filename = stored_name          # step 4: save the NAME in the database
            application.resume_skills = ", ".join(skills)      # skills as one text, like "python, flask"
            db.session.commit()
        except Exception:                                      # anything went wrong after saving the file
            db.session.rollback()                              # undo the database change
            ResumeService.delete_resume(stored_name)           # do not leave an orphan file on disk
            raise                                              # pass the same error upwards
        ResumeService.delete_resume(old_file)                  # step 5: remove the replaced resume
        logger.info("Resume attached: application id=%s file=%s", application_id, stored_name)
        return application 
    
    @staticmethod
    def delete(application_id):
        application = ApplicationService.get(application_id)   # raises not-found if the id does not exist
        resume_file = application.resume_filename              # remember the file name BEFORE the row is gone
        db.session.delete(application)                         # mark the row for deletion
        db.session.commit()                                    # delete the row for real
        ResumeService.delete_resume(resume_file)               # now remove the PDF from disk (safe if it is None)
        logger.info("Application deleted: id=%s", application_id)

    @staticmethod
    def search(user_id, status=None, company=None, role=None, page=1, per_page=10):   # paginated, filterable list
        query = JobApplication.query.filter_by(user_id=user_id)           # ALWAYS start with the owner's rows only
        if status is not None:                                            # optional filter: status
            query = query.filter_by(status=ApplicationService._to_status(status))   # a wrong text raises ValueError
        if company:                                                       # optional filter: company contains this text
            query = query.filter(JobApplication.company.ilike(f"%{company}%"))     # ilike ignores capital letters
        if role:                                                          # optional filter: role contains this text
            query = query.filter(JobApplication.role.ilike(f"%{role}%"))
        query = query.order_by(JobApplication.applied_date.desc(), JobApplication.id.desc())   # newest first, id breaks ties
        result = query.paginate(page=page, per_page=per_page, max_per_page=100, error_out=False)   # cut one page; a page past the end gives an empty list
        logger.info("Searched applications: user_id=%s total=%s page=%s", user_id, result.total, page)
        return result  

    @staticmethod
    def stats(user_id):
        rows = (
            db.session.query(JobApplication.status, func.count(JobApplication.id))
            .filter(JobApplication.user_id == user_id)
            .group_by(JobApplication.status)
            .all()
        )
        counts = {status.value: 0 for status in jobstatus}
        for status, count in rows:
            counts[status.value] = count
        return {"total": sum(counts.values()), "by_status": counts}
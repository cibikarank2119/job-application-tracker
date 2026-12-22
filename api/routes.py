from flask import Blueprint, jsonify, request                                  # Flask tools
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request         # read and check the token
from errors import error_response                                              # standard error reply
from schemas import Applicationschema                                          # data rules
from services.application_service import ApplicationService                    # the service
from services.exception import Applicationnotfound                             # "not found" error

api = Blueprint("api", __name__)                                               # group of routes
application_schema = Applicationschema()                                       # rules for create
update_schema = Applicationschema(partial=True, only=("company", "role", "status", "notes", "applied_date"))   # rules for update


@api.before_request                                                            # runs before every route here
def require_login():                                                           # the gate
    verify_jwt_in_request()                                                    # no valid token means 401


def current_user_id():                                                         # who is logged in?
    return int(get_jwt_identity())                                             # user id from the token


def get_my_application(application_id):                                        # fetch only my own job
    application = ApplicationService.get(application_id)                       # 404 if it doesn't exist
    if application.user_id != current_user_id():                               # someone else's job?
        raise Applicationnotfound(application_id)                              # hide it with a 404
    return application                                                         # it is mine


def application_to_dict(application):                                          # row to dictionary
    return {                                                                   # the reply fields
        "id": application.id,                                                  # job id
        "user_id": application.user_id,                                        # owner id
        "company": application.company,                                        # company name
        "role": application.role,                                              # job role
        "status": application.status.value,                                    # status as text
        "applied_date": application.applied_date.isoformat(),                  # date as text
        "notes": application.notes,                                            # notes
        "resume_filename": application.resume_filename,                        # saved file name
        "resume_skills": application.resume_skills.split(", ") if application.resume_skills else [],   # skills list
    }                                                                          # end of dictionary


@api.post("/applications")                                                     # create
def create_application():                                                      # add a job
    valid = application_schema.load(request.get_json() or {})                  # check the data
    try:                                                                       # status may be wrong
        application = ApplicationService.create(                               # call the service
            user_id=current_user_id(),                                         # owner from token
            company=valid["company"],                                          # company
            role=valid["role"],                                                # role
            status=valid.get("status"),                                        # optional status
            notes=valid.get("notes"),                                          # optional notes
            applied_date=valid.get("applied_date"),                            # optional date
        )                                                                      # end of call
    except ValueError:                                                         # bad status text
        return error_response("Invalid status", "Status is not one of the allowed values", 400)   # reply 400
    return jsonify(application_to_dict(application)), 201                      # created


@api.get("/applications")                                                      # list
def list_applications():                                                       # my jobs
    try:                                                                       # status may be wrong
        applications = ApplicationService.list_all(user_id=current_user_id(), status=request.args.get("status"))   # only mine
    except ValueError:                                                         # bad status text
        return error_response("Invalid status", "Status is not one of the allowed values", 400)   # reply 400
    return jsonify([application_to_dict(a) for a in applications]), 200        # send the list


@api.get("/applications/<int:application_id>")                                 # get one
def get_application(application_id):                                           # one job
    return jsonify(application_to_dict(get_my_application(application_id))), 200   # only if mine


@api.put("/applications/<int:application_id>")                                 # update
def update_application(application_id):                                        # change a job
    get_my_application(application_id)                                         # stop if not mine
    changes = update_schema.load(request.get_json() or {})                     # check the data
    if not changes:                                                            # nothing sent
        return error_response("Bad request", "No valid fields to update", 400)   # reply 400
    try:                                                                       # status may be wrong
        application = ApplicationService.update(application_id, **changes)     # save changes
    except ValueError:                                                         # bad status text
        return error_response("Invalid status", "Status is not one of the allowed values", 400)   # reply 400
    return jsonify(application_to_dict(application)), 200                      # updated job


@api.delete("/applications/<int:application_id>")                              # delete
def delete_application(application_id):                                        # remove a job
    get_my_application(application_id)                                         # stop if not mine
    ApplicationService.delete(application_id)                                  # delete it
    return "", 204                                                             # done


@api.post("/applications/<int:application_id>/resume")                         # upload resume
def upload_resume(application_id):                                             # attach a PDF
    get_my_application(application_id)                                         # stop if not mine
    application = ApplicationService.upload_resume(application_id, request.files.get("resume"))   # save it
    return jsonify(application_to_dict(application)), 200                      # updated job
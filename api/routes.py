from flask import Blueprint, jsonify, request       # Flask tools for routes and JSON replies
from services.application_service import ApplicationService   # the service (the chef)
from services.exception import Applicationnotfound, Duplicateapplication         # our own error
from datetime import date    # needed to read a date sent as text
from marshmallow import ValidationError    # the error Marshmallow raises when data is bad
from schemas import Applicationschema      # our rule sheet from schemas.py
from errors import error_response    # our helper that builds {error, details, status_code}

api = Blueprint("api", __name__)    # a group of routes, named "api"
application_schema = Applicationschema()   # create the rule sheet once, reuse it in every route
update_schema = Applicationschema(partial=True, only=("company", "role", "status", "notes", "applied_date"))   # for PUT: fields are optional, and only these can change
def application_to_dict(application):    # turns one database row into a plain dictionary
    return {
        "id": application.id,                                   # the job's own number
        "user_id": application.user_id,                         # the owner
        "company": application.company,                         # company name
        "role": application.role,                               # job role
        "status": application.status.value,                     # text like "applied", not the enum object
        "applied_date": application.applied_date.isoformat(),   # date as text, e.g. 2026-12-16
        "notes": application.notes,                             # optional notes
        "resume_filename": application.resume_filename,                    # None when no resume yet
        "resume_skills": application.resume_skills.split(", ") if application.resume_skills else [],   # text back to a list
    }


@api.post("/applications")                   # runs for POST /api/applications
def create_application():
    data = request.get_json() or {}          # read the JSON body; use {} if none was sent
    valid = application_schema.load(data)    # bad data raises ValidationError (errors.py replies 400)

    try:
        application = ApplicationService.create(     # the route only calls the service
            user_id=valid["user_id"],                # use the CHECKED data, not raw data
            company=valid["company"],                # checked company
            role=valid["role"],                      # checked role
            status=valid.get("status"),              # optional; the service sets the default
            notes=valid.get("notes"),                # optional
        )
    except ValueError:                               # a status text that is not in the enum
        return error_response("Invalid status", "Status is not one of the allowed values", 400)   # same error shape

    return jsonify(application_to_dict(application)), 201   # 201 = created

@api.get("/applications")                    # runs for GET /api/applications
def list_applications():
    user_id = request.args.get("user_id", type=int)   # reads ?user_id=1 from the address
    status = request.args.get("status")               # reads ?status=offer (optional)
    try:
        applications = ApplicationService.list_all(user_id=user_id, status=status)  # the service does the work
    except ValueError:                                # a status text that is not in the enum
        return error_response("Invalid status", "Status is not one of the allowed values", 400)   # same error shape
    return jsonify([application_to_dict(a) for a in applications]), 200   # a list of dictionaries


@api.get("/applications/<int:application_id>")       # runs for GET /applications/5
def get_application(application_id):                 # Flask passes the number from the address
    application = ApplicationService.get(application_id)   # not found raises Applicationnotfound, errors.py replies 404
    return jsonify(application_to_dict(application)), 200  # send the job back

@api.put("/applications/<int:application_id>")       # runs for PUT /applications/5
def update_application(application_id):
    data = request.get_json() or {}                  # read the JSON body
    changes = update_schema.load(data)               # bad data raises ValidationError, errors.py replies 400; the date is also converted here

    if not changes:                                  # nothing to update
        return error_response("Bad request", "No valid fields to update", 400)   # same error shape

    try:
        application = ApplicationService.update(application_id, **changes)   # not found or duplicate are handled by errors.py
    except ValueError:                               # a status text that isn't in the enum
        return error_response("Invalid status", "Status is not one of the allowed values", 400)  # same error shape

    return jsonify(application_to_dict(application)), 200   # send back the updated job


@api.delete("/applications/<int:application_id>")    # runs for DELETE /applications/5
def delete_application(application_id):
    ApplicationService.delete(application_id)        # not found raises Applicationnotfound, errors.py replies 404
    return "", 204                                   # 204 = success, nothing to send back

@api.post("/applications/<int:application_id>/resume")     # POST /api/applications/5/resume
def upload_resume(application_id):
    file = request.files.get("resume")                     # the form field must be named "resume"
    application = ApplicationService.upload_resume(application_id, file)   # the service does all the work
    return jsonify(application_to_dict(application)), 200  # errors are answered by errors.py
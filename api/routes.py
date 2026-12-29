from flask import Blueprint, jsonify, request, Response                            
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request    
from datetime import date   
from services.csv_service import export_csv 
from errors import error_response                                              
from schemas import Applicationschema                                         
from services.application_service import ApplicationService                   
from services.exception import Applicationnotfound     
from flask_openapi3 import APIBlueprint, Tag  
from schemas import Applicationschema, Applicationupdateschema
from pydantic import BaseModel  
import logging
from smtplib import SMTPException
from models import db
from models.user import User
from services.digest_service import send_weekly_digest
from services.csv_service import error_log_csv, export_csv, import_csv
from dataclasses import asdict
from services.cache import cache
from services.jobs_service import Jobsearcherror, search_jobs
jobs_logger = logging.getLogger("jobs")
jobs_logger.setLevel(logging.INFO)
jobs_logger.addHandler(logging.StreamHandler()) 
from typing import Any
from pydantic import Field                                                  



class ApplicationPath(BaseModel):
    application_id: int
api = APIBlueprint("api", __name__, abp_tags=[Tag(name="Applications")], abp_security=[{"jwt": []}])      
application_schema = Applicationschema()                                       
update_schema = Applicationupdateschema(partial=True, only=("company", "role", "status", "notes", "applied_date", "interview_at"))

class CreateBody(BaseModel):                                                  
    company: Any = Field(None, json_schema_extra={"type": "string", "example": "TCS"}) 
    role: Any = Field(None, json_schema_extra={"type": "string", "example": "Developer"})   
    status: Any = Field(None, json_schema_extra={"type": "string", "example": "applied"})   
    applied_date: Any = Field(None, json_schema_extra={"type": "string", "example": "2026-12-23"}) 
    notes: Any = Field(None, json_schema_extra={"type": "string", "example": "Applied online"})  
class ListQuery(BaseModel):                                                    
    page: Any = Field(None, json_schema_extra={"type": "integer", "example": 1})   # page number
    per_page: Any = Field(None, json_schema_extra={"type": "integer", "example": 2})   # rows per page
    status: Any = Field(None, json_schema_extra={"type": "string"})            # filter by status
    company: Any = Field(None, json_schema_extra={"type": "string"})           # filter by company
    role: Any = Field(None, json_schema_extra={"type": "string"})              # filter by role
@api.before_request                                                            # runs before every route here
def require_login():                                                           # the gate
    verify_jwt_in_request()                                                    # no valid token means 401
def current_user_id():                                                         # who is logged in?
    return int(get_jwt_identity())                                            # user id from the token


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
def create_application(body: CreateBody):                                                      # add a job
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


@api.get("/applications")
def list_applications(query:ListQuery):
    page = request.args.get("page", default=1, type=int)
    per_page = request.args.get("per_page", default=10, type=int)
    if page < 1 or per_page < 1:
        return error_response("Bad request", "page and per_page must be 1 or more", 400)
    try:
        result = ApplicationService.search(
            user_id=current_user_id(),
            status=request.args.get("status"),
            company=request.args.get("company"),
            role=request.args.get("role"),
            page=page,
            per_page=per_page,
        )
    except ValueError:
        return error_response("Invalid status", "Status is not one of the allowed values", 400)
    response = jsonify([application_to_dict(a) for a in result.items])
    response.headers["X-Total-Count"] = str(result.total)
    response.headers["X-Page"] = str(result.page)
    response.headers["X-Per-Page"] = str(result.per_page)
    response.headers["X-Total-Pages"] = str(result.pages)
    return response, 200    



@api.get("/applications/<int:application_id>")                                 # get one
def get_application(path: ApplicationPath):                                    # receives the id inside "path"
    application_id = path.application_id                                       # take the id out
    return jsonify(application_to_dict(get_my_application(application_id))), 200   # only if mine


@api.patch("/applications/<int:application_id>")                               # update
def update_application(path: ApplicationPath, body: CreateBody):                                 # change a job
    application_id = path.application_id                                       # take the id out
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
def delete_application(path: ApplicationPath):                                 # remove a job
    application_id = path.application_id                                       # take the id out
    get_my_application(application_id)                                         # stop if not mine
    ApplicationService.delete(application_id)                                  # delete it
    return "", 204                                                             # done


@api.post("/applications/<int:application_id>/resume")                         # upload resume
def upload_resume(path: ApplicationPath):                                      # attach a PDF
    application_id = path.application_id                                       # take the id out
    get_my_application(application_id)                                         # stop if not mine
    application = ApplicationService.upload_resume(application_id, request.files.get("resume"))   # save it
    return jsonify(application_to_dict(application)), 200                      # updated job


@api.get("/applications/stats")                                                # counts by status
def application_stats():                                                       # my counts only
    return jsonify(ApplicationService.stats(current_user_id())), 200           # send them

class JobQuery(BaseModel):
    q: Any = Field(None, json_schema_extra={"type": "string", "example": "python"})
    location: Any = Field(None, json_schema_extra={"type": "string", "example": "chennai"})

@api.get("/jobs/search")
def search_job_suggestions(query: JobQuery):
    keyword = request.args.get("q", "").strip().lower()
    location = request.args.get("location", "").strip().lower()
    if not keyword:
        return error_response("Bad request", "q is required", 400)

    cache_key = f"jobs:{keyword}:{location}"
    results = cache.get(cache_key)
    if results is not None:
        jobs_logger.info("cache hit: %s", cache_key)
    else:
        try:
            results = [asdict(job) for job in search_jobs(keyword, location)]
        except Jobsearcherror as error:
            return error_response("Job search failed", str(error), 502)
        cache.set(cache_key, results)
        jobs_logger.info("cache miss: %s", cache_key)

    return jsonify({"source": "Jobs by Adzuna", "results": results}), 200

@api.post("/digest/send")
def trigger_weekly_digest():
    user = db.session.get(User, current_user_id())
    try:
        count = send_weekly_digest(user)
    except (SMTPException, OSError):
        return error_response("Email failed", "Could not send the digest email", 502)
    return jsonify({"message": "Digest sent", "applications": count}), 200

@api.get("/applications/export")
def export_applications():
    text = export_csv(current_user_id())
    filename = f"applications_{date.today().isoformat()}.csv"
    return Response(
        "\ufeff" + text,
        mimetype="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )

@api.post("/applications/import")
def import_applications():
    upload = request.files.get("file")
    if upload is None or not upload.filename:
        return error_response("Bad request", "Upload a CSV file in the 'file' field", 400)
    summary = import_csv(current_user_id(), upload.read())
    if request.args.get("errors") == "csv":
        filename = f"import_errors_{date.today().isoformat()}.csv"
        response = Response(
            "\ufeff" + error_log_csv(summary),
            mimetype="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )
        response.headers["X-Created"] = str(summary["created"])
        response.headers["X-Updated"] = str(summary["updated"])
        response.headers["X-Skipped"] = str(summary["skipped"])
        return response
    return jsonify({
        "created": summary["created"],
        "updated": summary["updated"],
        "skipped": summary["skipped"],
        "errors": [
            {"row": error["row"], "reason": error["reason"]}
            for error in summary["errors"]
        ],
    }), 200
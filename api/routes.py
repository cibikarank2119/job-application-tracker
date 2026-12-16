from flask import Blueprint, jsonify, request       # Flask tools for routes and JSON replies
from services.application_service import ApplicationService   # the service (the chef)
from services.exception import Applicationnotfound, Duplicateapplication         # our own error
from datetime import date    # needed to read a date sent as text

api = Blueprint("api", __name__)    # a group of routes, named "api"
def application_to_dict(application):    # turns one database row into a plain dictionary
    return {
        "id": application.id,                                   # the job's own number
        "user_id": application.user_id,                         # the owner
        "company": application.company,
        "role": application.role,
        "status": application.status.value,                     # text like "applied", not the enum object
        "applied_date": application.applied_date.isoformat(),   # date as text, e.g. 2026-12-16
        "notes": application.notes,
    }


@api.post("/applications")                  # runs when someone sends POST to /applications
def create_application():
    data = request.get_json() or {}         # read the JSON body; use {} if none was sent

    for field in ("user_id", "company", "role"):     # these three are required
        if field not in data:
            return jsonify({"error": f"{field} is required"}), 400   # 400 = bad request

    try:
        application = ApplicationService.create(     # the route only calls the service
            user_id=data["user_id"],
            company=data["company"],
            role=data["role"],
            status=data.get("status"),               # optional; the service defaults it
            notes=data.get("notes"),                 # optional
        )
    except Duplicateapplication as error:            # same company and role already exist
        return jsonify({"error": str(error)}), 409   # 409 = conflict
    except ValueError:                               # a status text that isn't in the enum
        return jsonify({"error": "Invalid status"}), 400

    return jsonify(application_to_dict(application)), 201   # 201 = created
@api.get("/applications")                    # runs for GET /applications
def list_applications():
    user_id = request.args.get("user_id", type=int)   # reads ?user_id=1 from the address
    status = request.args.get("status")               # reads ?status=offer (optional)
    try:
        applications = ApplicationService.list_all(user_id=user_id, status=status)  # the service does the work
    except ValueError:                                # a status text that isn't in the enum
        return jsonify({"error": "Invalid status"}), 400
    return jsonify([application_to_dict(a) for a in applications]), 200   # a list of dictionaries


@api.get("/applications/<int:application_id>")       # runs for GET /applications/5
def get_application(application_id):                 # Flask passes the number from the address
    try:
        application = ApplicationService.get(application_id)   # the service looks it up
    except Applicationnotfound as error:             # no such id
        return jsonify({"error": str(error)}), 404   # 404 = not found
    return jsonify(application_to_dict(application)), 200

@api.put("/applications/<int:application_id>")       # runs for PUT /applications/5
def update_application(application_id):
    data = request.get_json() or {}                  # read the JSON body
    allowed = ("company", "role", "status", "notes", "applied_date")   # only these can change
    changes = {k: data[k] for k in allowed if k in data}   # keep only allowed fields that were sent

    if not changes:                                  # nothing to update
        return jsonify({"error": "No valid fields to update"}), 400

    if "applied_date" in changes:                    # JSON sends dates as text, so convert it
        try:
            changes["applied_date"] = date.fromisoformat(changes["applied_date"])  # "2026-12-20" -> date
        except (ValueError, TypeError):              # wrong format
            return jsonify({"error": "applied_date must look like 2026-12-20"}), 400

    try:
        application = ApplicationService.update(application_id, **changes)   # the service does the work
    except Applicationnotfound as error:             # no such id
        return jsonify({"error": str(error)}), 404
    except Duplicateapplication as error:            # would clash with another job
        return jsonify({"error": str(error)}), 409
    except ValueError:                               # a status text that isn't in the enum
        return jsonify({"error": "Invalid status"}), 400

    return jsonify(application_to_dict(application)), 200   # send back the updated job


@api.delete("/applications/<int:application_id>")    # runs for DELETE /applications/5
def delete_application(application_id):
    try:
        ApplicationService.delete(application_id)    # the service deletes it
    except Applicationnotfound as error:             # no such id
        return jsonify({"error": str(error)}), 404
    return "", 204                                   # 204 = success, nothing to send back
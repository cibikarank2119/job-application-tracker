from flask import jsonify                       # to send JSON replies
from marshmallow import ValidationError         # the error our schema raises
from services.exception import Applicationnotfound, Duplicateapplication,Invalidresumefile,Duplicateuser, Invalidcredentials,Invalidcsvfile   
from werkzeug.exceptions import HTTPException    # the parent class of all Flask web errors

def error_response(error, details, status_code):    # one helper, so all errors look the same
    return jsonify({                                # build the JSON reply
        "error": error,                             # short title, e.g. "Not found"
        "details": details,                         # more information about the problem
        "status_code": status_code,                 # same number as the HTTP status
    }), status_code                                 # send the reply with that status


def register_error_handlers(app):                   # we call this once from the main app file

    @app.errorhandler(ValidationError)              # runs when the schema finds bad data
    def handle_validation_error(e):                 # e = the error object
        return error_response("Validation failed", e.messages, 400)   # messages = field-wise problems

    @app.errorhandler(Applicationnotfound)          # runs when the service cannot find an application
    def handle_not_found(e):                        # e = the error object
        return error_response("Not found", str(e), 404)   # str(e) = the message we wrote in the service

    @app.errorhandler(Duplicateapplication)         # runs when the same company and role already exist
    def handle_duplicate(e):                        # e = the error object
        return error_response("Duplicate application", str(e), 409)   # 409 = conflict
    
    @app.errorhandler(Duplicateuser)                # runs whenever the service raises this error
    def handle_duplicate_user(e):
        return error_response("Duplicate user", str(e), 409)       # same shape, status 409

    @app.errorhandler(Invalidcredentials)
    def handle_invalid_credentials(e):
        return error_response("Invalid credentials", str(e), 401)  # 401 = not logged in

    @app.errorhandler(400)                          # runs for any other 400 bad request
    def handle_400(e):                              # e = the error object
        return error_response("Bad request", str(e.description), 400)   # description = Flask's reason

    @app.errorhandler(404)                          # runs when the URL or page does not exist
    def handle_404(e):                              # e = the error object
        return error_response("Not found", str(e.description), 404)   # description = Flask's reason

    @app.errorhandler(500)                          # runs when our code crashes
    def handle_500(e):                              # e = the error object
        return error_response("Internal server error", "Something went wrong on the server", 500)  # safe message

    @app.errorhandler(HTTPException)       # runs for any web error that has no handler of its own (405, 415, ...)
    def handle_http_exception(e):        # e = the error object
        return error_response(e.name, str(e.description), e.code)   # e.name = title, e.description = reason, e.code = the number
    
    @app.errorhandler(Invalidresumefile)            # runs whenever the service raises this error
    def handle_invalid_resume(e):
        return error_response("Invalid resume file", str(e), 400)   # same format, status 400

    @app.errorhandler(Invalidcsvfile)
    def handle_invalid_csv(e):
        return error_response("Invalid CSV file", str(e), 400)
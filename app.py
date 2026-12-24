import os
from dotenv import load_dotenv
load_dotenv()
from api.routes import api                       # the group of routes we wrote
from errors import register_error_handlers       # NEW: our error handlers from errors.py
from flask import Flask
from flask_migrate import Migrate
from models import db 
from models import job_application, user, tokens_blocklist
from api.files import files                       # the file-serving routes  
from datetime import timedelta                           # for the token lifetimes
from flask_jwt_extended import JWTManager 
from flask_openapi3 import Info, OpenAPI               # the JWT system
from api.Auth import auth                                # the /auth routes (use api.Auth if you kept the capital)
from services.auth_service import AuthService            # we need its is_revoked check            
from errors import register_error_handlers, error_response


info = Info(title="Job Application Tracker API", version="1.0.0")
jwt_scheme = {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"}
app = OpenAPI(__name__, info=info, security_schemes={"jwt": jwt_scheme})
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024    # reject uploads bigger than 5 MB and the error handler gives 413
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ["DATABASE_URL"]
app.config["JWT_SECRET_KEY"] = os.environ["JWT_SECRET_KEY"]          # the signing key, read from .env
app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(minutes=15)       # a short-lived pass
app.config["JWT_REFRESH_TOKEN_EXPIRES"] = timedelta(days=7)          # a longer-lived pass
db.init_app(app)   # attach this db to this app
migrate = Migrate(app, db)  #switch on migrate
app.register_api(api, url_prefix="/api")                                 
app.register_blueprint(files)   
app.register_blueprint(auth)                             # /auth/register, /login, /refresh, /logout                  # no prefix, so the address is /files/<filename>
register_error_handlers(app)                      # NEW: switch on the 400, 404 and 500 handlers
jwt = JWTManager(app)                                    # switch JWT on for this app


@jwt.token_in_blocklist_loader                           # runs on every protected request
def is_token_revoked(jwt_header, jwt_payload):
    return AuthService.is_revoked(jwt_payload["jti"])    # True means "this token was logged out"


@jwt.unauthorized_loader                                 # no token was sent at all
def missing_token(reason):
    return error_response("Unauthorized", "Missing or malformed Authorization header", 401)


@jwt.invalid_token_loader                                # the token is damaged or has a wrong signature
def invalid_token(reason):
    return error_response("Unauthorized", "Invalid token", 401)


@jwt.expired_token_loader                                # the token's lifetime is over
def expired_token(jwt_header, jwt_payload):
    return error_response("Unauthorized", "Token has expired", 401)


@jwt.revoked_token_loader                                # the token is on the blocklist
def revoked_token(jwt_header, jwt_payload):
    return error_response("Unauthorized", "Token has been revoked", 401)
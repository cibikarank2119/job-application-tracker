import os
from dotenv import load_dotenv
load_dotenv()
from services.cache import cache
from services.mail import mail
from api.routes import api                         
from flask import Flask
from flask_migrate import Migrate
from models import db 
from models import job_application, user, tokens_blocklist, status_history
from api.files import files                      
from datetime import timedelta                        
from flask_jwt_extended import JWTManager   
from flask_openapi3 import Info, OpenAPI              
from api.Auth import auth                               
from services.auth_service import AuthService                    
from errors import register_error_handlers, error_response


info = Info(title="Job Application Tracker API", version="1.0.0")
jwt_scheme = {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"}
app = OpenAPI (__name__, info=info, security_schemes={"jwt": jwt_scheme})
cache.init_app(app, config={
    "CACHE_TYPE": os.getenv("CACHE_TYPE", "RedisCache"),
    "CACHE_REDIS_URL": os.getenv("REDIS_URL", "redis://localhost:6379/0"),
    "CACHE_DEFAULT_TIMEOUT": 1800,
})
app.config.update(
    MAIL_SERVER=os.getenv("MAIL_SERVER", "sandbox.smtp.mailtrap.io"),
    MAIL_PORT=int(os.getenv("MAIL_PORT", "2525")),
    MAIL_USERNAME=os.getenv("MAIL_USERNAME"),
    MAIL_PASSWORD=os.getenv("MAIL_PASSWORD"),
    MAIL_USE_TLS=True,
    MAIL_DEFAULT_SENDER="tracable@example.com",
)
mail.init_app(app)
if os.getenv("ENABLE_SCHEDULER") == "true":
    from services.schedular import start_scheduler
    start_scheduler(app)
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024   
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ["DATABASE_URL"]
app.config["JWT_SECRET_KEY"] = os.environ["JWT_SECRET_KEY"]         
app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(minutes=15)      
app.config["JWT_REFRESH_TOKEN_EXPIRES"] = timedelta(days=7)         
db.init_app(app)   
migrate = Migrate(app, db) 
app.register_api(api, url_prefix="/api")                                 
app.register_blueprint(files)   
app.register_blueprint(auth)                                             
register_error_handlers(app)                    
jwt = JWTManager(app)                                   


@jwt.token_in_blocklist_loader                         
def is_token_revoked(jwt_header, jwt_payload):
    return AuthService.is_revoked(jwt_payload["jti"])   


@jwt.unauthorized_loader                              
def missing_token(reason):
    return error_response("Unauthorized", "Missing or malformed Authorization header", 401)


@jwt.invalid_token_loader                             
def invalid_token(reason):
    return error_response("Unauthorized", "Invalid token", 401)


@jwt.expired_token_loader                               
def expired_token(jwt_header, jwt_payload):
    return error_response("Unauthorized", "Token has expired", 401)


@jwt.revoked_token_loader                              
def revoked_token(jwt_header, jwt_payload):
    return error_response("Unauthorized", "Token has been revoked", 401)
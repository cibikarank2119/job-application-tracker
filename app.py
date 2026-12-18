import os
from dotenv import load_dotenv
load_dotenv()
from api.routes import api    # the group of routes we wrote
from errors import register_error_handlers    # NEW: our error handlers from errors.py
from flask import Flask
from flask_migrate import Migrate
from models import db
from models import job_application, user
from api.files import files          # the file-serving routes              

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024    # reject uploads bigger than 5 MB and the error handler gives 413
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ["DATABASE_URL"]
db.init_app(app)   # attach this db to this app
migrate = Migrate(app, db)  #switch on migrate
app.register_blueprint(api, url_prefix="/api")    # plug the routes in, and put /api in front of every route
app.register_blueprint(files)        # no prefix, so the address is /files/<filename>
register_error_handlers(app)    # NEW: switch on the 400, 404 and 500 handlers
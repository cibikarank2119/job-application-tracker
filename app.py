import os
from dotenv import load_dotenv
load_dotenv()
from api.routes import api    # the group of routes we wrote
from flask import Flask
from flask_migrate import Migrate
from models import db
from models import job_application, user

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ["DATABASE_URL"]
db.init_app(app)   # attach this db to this app
migrate = Migrate(app, db)  #switch on migrate
app.register_blueprint(api)    # plug the routes into the app
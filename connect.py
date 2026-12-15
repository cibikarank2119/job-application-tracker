
from flask import Flask # tool to create application
from flask_sqlalchemy import SQLAlchemy  # flask to Database(postgres) connector ORM
from sqlalchemy import text # tool to send sql plain for safety (sql alchemy dosent know sqlcode in your LOC)

app = Flask(__name__) #flask obj
app.config["SQLALCHEMY_DATABASE_URI"] = "postgresql+psycopg://postgres:Pp8#tracker@localhost:5433/jobtracker" #DB Config
db = SQLAlchemy(app) # initilazie of sqlalchemy, link db to app
class Job(db.Model):  # create table
    id = db.Column(db.Integer, primary_key=True) # easy to random access unique number
    company = db.Column(db.String(100))
    role = db.Column(db.String(100))
    status = db.Column(db.String(20))




with app.app_context():  #we locally run alone file(connect.py), flask dosent load db settings(properties) automatically. so, we use this command.
    db.session.execute(text("SELECT 1"))
    print("Connected to Postgres!")
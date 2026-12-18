
import enum      
from datetime import date
from models import db

class jobstatus(enum.Enum):  # enum is a fixed list of choices like dropdown
    APPLIED = "applied"
    PHONESCREEN = "phonescreen"
    INTERVIEW = "interview"
    OFFER = "offer"
    REJECTED = "rejected"

class JobApplication(db.Model):
    __tablename__ = "job_applications_details"
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False) #foreign key is column in one table that stores a primary key of another table to connect their matching rows and prevent broken links
    id = db.Column(db.Integer, primary_key=True)
    company = db.Column(db.String(100), nullable=False)  # nullable=false means no empty space and true means ok for empty space.
    role = db.Column(db.String(100), nullable=False)
    status = db.Column(db.Enum(jobstatus), nullable=False, default=jobstatus.APPLIED) #db.Enum(jobstatus) is must take only in job status the 5 of them.
    applied_date = db.Column(db.Date, nullable=False, default=date.today)
    notes = db.Column(db.Text)  # long text, no character limit
    resume_filename = db.Column(db.String(255))   # name of the saved PDF only, not the full path
    resume_skills = db.Column(db.Text)            # skills found in the resume, comma-separated
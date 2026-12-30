
import enum      
from datetime import date, datetime
from models import db

class jobstatus(enum.Enum): 
    APPLIED = "applied"
    PHONESCREEN = "phonescreen"
    INTERVIEW = "interview"
    OFFER = "offer"
    REJECTED = "rejected"

class JobApplication(db.Model):
    __tablename__ = "job_applications_details"
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False) 
    id = db.Column(db.Integer, primary_key=True)
    company = db.Column(db.String(100), nullable=False) 
    role = db.Column(db.String(100), nullable=False)
    status = db.Column(db.Enum(jobstatus), nullable=False, default=jobstatus.APPLIED) 
    applied_date = db.Column(db.Date, nullable=False, default=date.today)
    notes = db.Column(db.Text) 
    resume_filename = db.Column(db.String(255))  
    resume_skills = db.Column(db.Text)           
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now, server_default=db.func.now())
    interview_at = db.Column(db.DateTime)
    reminder_sent_at = db.Column(db.DateTime)
    
from models import db

class StatusHistory(db.Model):
    __tablename__ = "status_history"

    id = db.Column(db.Integer, primary_key=True)
    application_id = db.Column(
        db.Integer,
        db.ForeignKey("job_applications_details.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    status = db.Column(db.String(20), nullable=False)
    changed_at = db.Column(db.DateTime, nullable=False, server_default=db.func.now())

    application = db.relationship(
        "JobApplication",
        backref=db.backref("history", cascade="all, delete-orphan"),
    )
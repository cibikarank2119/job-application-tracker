from models import db

class User(db.Model):
    __tablename__ = "users"
    id=db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)   # unique means the 2 rows cant take the same varibale like email.
    password_hash = db.Column(db.String(200),nullable=False)      # hash means the password has scrambled into plain text password.
    created_at = db.Column(db.DateTime,server_default=db.func.now())  # server default means user enter firstinme it shows empty space,
                                                                           #continue of function.now() means it will hold the now time and date.

    jobs = db.relationship("JobApplication", backref="user")  # backref means Automatically creates reverse user to job application
                                                              # db.relationship is Python shortcut in SQLAlchemy that uses a foreign key behind the scenes to let you easily access connected records from another table using dot notation
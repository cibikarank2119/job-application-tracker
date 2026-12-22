from models import db                                     # the shared database object

class TokenBlocklist(db.Model):                           # a list of cancelled tokens
    __tablename__ = "tokens_blocklist"                     # the table name in Postgres

    id = db.Column(db.Integer, primary_key=True)          # the row's own number
    jti = db.Column(db.String(36), nullable=False, unique=True, index=True)   # the token's unique id; indexed because we search it on every request
    token_type = db.Column(db.String(10), nullable=False)                     # "access" or "refresh"
    user_id = db.Column(db.Integer, nullable=True)                            # who owned the token, kept for records
    created_at = db.Column(db.DateTime, server_default=db.func.now())         # when it was cancelled
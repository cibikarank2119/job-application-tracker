from flask_jwt_extended import create_access_token, create_refresh_token   # make the two kinds of tokens
from werkzeug.security import check_password_hash, generate_password_hash  # hash and check passwords

from models import db                                      # the shared database object
from models.tokens_blocklist import TokenBlocklist         # the cancelled-token table (your spelling)
from models.user import User                               # the user table
from services.exception import Duplicateuser, Invalidcredentials   # our own errors
from services.logger import get_logger                     # our logger

logger = get_logger()                                      # one logger for this file


class AuthService:                                         # all account logic in one place

    @staticmethod
    def _clean_email(email):                               # helper: same email, same spelling
        return email.strip().lower()                       # "Karan@X.com " and "karan@x.com" are one account

    @staticmethod
    def register(email, password):
        email = AuthService._clean_email(email)
        if User.query.filter_by(email=email).first():      # is the email already taken?
            logger.warning("Register failed: email already used")
            raise Duplicateuser(email)
        user = User(email=email, password_hash=generate_password_hash(password))   # store a hash, never the password
        db.session.add(user)                               # put it on the waiting list
        db.session.commit()                                # save it
        logger.info("User registered: id=%s", user.id)     # log the id, never the password
        return user

    @staticmethod
    def login(email, password):
        email = AuthService._clean_email(email)
        user = User.query.filter_by(email=email).first()   # find the user, or None
        if user is None or not check_password_hash(user.password_hash, password):
            logger.warning("Login failed")                 # the same message for a wrong email and a wrong password
            raise Invalidcredentials()
        access_token = create_access_token(identity=str(user.id))     # short-lived pass; the id must be text
        refresh_token = create_refresh_token(identity=str(user.id))   # long-lived pass
        logger.info("User logged in: id=%s", user.id)
        return {"access_token": access_token, "refresh_token": refresh_token}

    @staticmethod
    def refresh(user_id):                                  # a new access token for a logged-in user
        return create_access_token(identity=str(user_id))

    @staticmethod
    def revoke_token(jwt_payload):                         # the decoded token from the request
        jti = jwt_payload["jti"]                           # the token's unique id
        if TokenBlocklist.query.filter_by(jti=jti).first():   # already cancelled, so logging out twice is harmless
            return
        db.session.add(TokenBlocklist(
            jti=jti,
            token_type=jwt_payload["type"],                # "access" or "refresh"
            user_id=int(jwt_payload["sub"]),               # the owner's id (stored as text in the token)
        ))
        db.session.commit()
        logger.info("Token revoked: type=%s user_id=%s", jwt_payload["type"], jwt_payload["sub"])

    @staticmethod
    def is_revoked(jti):                                   # called on every protected request
        return TokenBlocklist.query.filter_by(jti=jti).first() is not None
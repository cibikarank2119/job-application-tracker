from flask import Blueprint, jsonify, request                  # Flask tools for routes and JSON
from flask_jwt_extended import get_jwt, get_jwt_identity, jwt_required   # read and require tokens

from schemas import Loginschema, Registerschema                # the two schemas we just wrote
from services.auth_service import AuthService                  # the account logic

auth = Blueprint("auth", __name__, url_prefix="/auth")         # all routes here start with /auth
register_schema = Registerschema()                             # one ready-to-use copy of each
login_schema = Loginschema()


@auth.post("/register")                                        # POST /auth/register
def register():
    valid = register_schema.load(request.get_json() or {})     # check the data; a bad request becomes a 400
    user = AuthService.register(valid["email"], valid["password"])   # the service does the work
    return jsonify({"id": user.id, "email": user.email}), 201  # never send the password or its hash back


@auth.post("/login")                                           # POST /auth/login
def login():
    valid = login_schema.load(request.get_json() or {})
    tokens = AuthService.login(valid["email"], valid["password"])   # wrong details raise Invalidcredentials (401)
    return jsonify(tokens), 200                                # the access token and the refresh token


@auth.post("/refresh")                                         # POST /auth/refresh
@jwt_required(refresh=True)                                    # only a REFRESH token is accepted here
def refresh():
    new_access_token = AuthService.refresh(get_jwt_identity()) # the user id comes from the token
    return jsonify({"access_token": new_access_token}), 200


@auth.post("/logout")                                          # POST /auth/logout
@jwt_required(verify_type=False)                               # accepts an access token or a refresh token
def logout():
    AuthService.revoke_token(get_jwt())                        # cancel the token that was sent
    return jsonify({"message": "Token revoked"}), 200
import pytest  # testing tools
from services.auth_service import AuthService  # authentication service
from services.exception import Duplicateuser  # duplicate user error
from services.exception import Invalidcredentials  # incorrect login error
def test_login_success(app_context):  # test successful login
    AuthService.register("login@example.com", "TestPass123!")  # create user
    tokens = AuthService.login("login@example.com", "TestPass123!")  # login
    assert "access_token" in tokens  # check access token
    assert "refresh_token" in tokens  # check refresh token

def test_login_wrong_password(app_context):  # test incorrect password
    AuthService.register("wrong@example.com", "TestPass123!")  # create user
    with pytest.raises(Invalidcredentials):  # expect authentication error
        AuthService.login("wrong@example.com", "WrongPass123!")  # login with wrong password

def test_register_user(app_context):  # test user registration
    user = AuthService.register("naren@example.com", "TestPass123!")  # register user
    assert user.id is not None  # check user was saved
    assert user.email == "naren@example.com"  # check email
    assert user.password_hash != "TestPass123!"  # check password is hashed

def test_register_duplicate_email(app_context):  # test duplicate registration
    AuthService.register("naren@example.com", "TestPass123!")  # register first user
    with pytest.raises(Duplicateuser):  # expect duplicate error
        AuthService.register("naren@example.com", "AnotherPass123!")  # register again

def test_refresh_token(client, app_context):  # test token refresh
    AuthService.register("refresh@example.com", "TestPass123!")  # create user
    tokens = AuthService.login("refresh@example.com", "TestPass123!")  # login

    response = client.post(  # send refresh request
        "/auth/refresh",  # refresh endpoint
        headers={"Authorization": f"Bearer {tokens['refresh_token']}"}  # send refresh token
    )  # finish request
    assert response.status_code == 200  # refresh should succeed
    assert "access_token" in response.get_json()  # new access token exists

def test_logout_revokes_access_token(client, app_context):  # test logout
    AuthService.register("logout@example.com", "TestPass123!")  # create user
    tokens = AuthService.login("logout@example.com", "TestPass123!")  # login
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}  # access token
    logout_response = client.post("/auth/logout", headers=headers)  # logout request
    assert logout_response.status_code == 200  # logout succeeds
    protected_response = client.get("/api/applications", headers=headers)  # reuse old token
    assert protected_response.status_code == 401  # revoked token rejected
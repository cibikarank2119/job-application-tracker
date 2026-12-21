from models.job_application import jobstatus            # the status list
from tests.factories import ApplicationFactory, UserFactory   # one-line test data


def assert_error_shape(body, status_code):             # every error must have the same three keys
    assert set(body.keys()) == {"error", "details", "status_code"}
    assert body["status_code"] == status_code          # and the number inside matches the real status


# ---------- create (POST) ----------

def test_post_creates_application(client):
    user = UserFactory()
    response = client.post("/api/applications", json={"user_id": user.id, "company": "TCS", "role": "Dev"})
    assert response.status_code == 201                 # 201 = created
    assert response.get_json()["company"] == "TCS"
    assert response.get_json()["status"] == "applied"  # default status


def test_post_missing_company_returns_field_error(client):
    user = UserFactory()
    response = client.post("/api/applications", json={"user_id": user.id, "role": "Dev"})
    body = response.get_json()
    assert response.status_code == 400
    assert_error_shape(body, 400)
    assert "company" in body["details"]                # the error names the field


def test_post_blank_company_returns_400(client):       # spaces only
    user = UserFactory()
    response = client.post("/api/applications", json={"user_id": user.id, "company": "   ", "role": "Dev"})
    assert response.status_code == 400
    assert "company" in response.get_json()["details"]


def test_post_future_date_returns_400(client):
    user = UserFactory()
    response = client.post(
        "/api/applications",
        json={"user_id": user.id, "company": "TCS", "role": "Dev", "applied_date": "2999-01-01"},
    )
    assert response.status_code == 400
    assert "applied_date" in response.get_json()["details"]


def test_post_invalid_status_returns_400(client):
    user = UserFactory()
    response = client.post(
        "/api/applications",
        json={"user_id": user.id, "company": "TCS", "role": "Dev", "status": "banana"},
    )
    assert response.status_code == 400
    assert_error_shape(response.get_json(), 400)


def test_post_duplicate_returns_409(client):
    application = ApplicationFactory()                 # one already exists
    response = client.post(
        "/api/applications",
        json={"user_id": application.user_id, "company": application.company, "role": application.role},
    )
    assert response.status_code == 409                 # 409 = conflict
    assert_error_shape(response.get_json(), 409)


# ---------- read (GET) ----------

def test_get_one_returns_application(client):
    application = ApplicationFactory()
    response = client.get(f"/api/applications/{application.id}")
    assert response.status_code == 200
    assert response.get_json()["id"] == application.id


def test_get_missing_returns_404_in_standard_format(client):
    response = client.get("/api/applications/999999")
    assert response.status_code == 404
    assert_error_shape(response.get_json(), 404)


def test_list_can_filter_by_status(client):
    user = UserFactory()
    ApplicationFactory(user=user, status=jobstatus.APPLIED)
    offer = ApplicationFactory(user=user, status=jobstatus.OFFER)
    response = client.get("/api/applications?status=offer")
    assert response.status_code == 200
    assert [a["id"] for a in response.get_json()] == [offer.id]   # only the offer comes back


# ---------- update (PUT) ----------

def test_put_updates_status(client):
    application = ApplicationFactory()
    response = client.put(f"/api/applications/{application.id}", json={"status": "interview"})
    assert response.status_code == 200
    assert response.get_json()["status"] == "interview"


def test_put_with_no_fields_returns_400(client):       # nothing to change
    application = ApplicationFactory()
    response = client.put(f"/api/applications/{application.id}", json={})
    assert response.status_code == 400
    assert_error_shape(response.get_json(), 400)


def test_put_missing_returns_404(client):
    response = client.put("/api/applications/999999", json={"notes": "x"})
    assert response.status_code == 404
    assert_error_shape(response.get_json(), 404)


# ---------- delete ----------

def test_delete_then_get_returns_404(client):
    application = ApplicationFactory()
    response = client.delete(f"/api/applications/{application.id}")
    assert response.status_code == 204                 # 204 = done, nothing to send back
    assert client.get(f"/api/applications/{application.id}").status_code == 404   # it is really gone


# ---------- other errors ----------

def test_unknown_url_returns_404_in_standard_format(client):
    response = client.get("/api/nothing-here")
    assert response.status_code == 404
    assert_error_shape(response.get_json(), 404)


def test_wrong_method_returns_405_in_standard_format(client):
    response = client.patch("/api/applications")       # this route does not accept PATCH
    assert response.status_code == 405
    assert_error_shape(response.get_json(), 405)
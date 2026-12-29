import io
from services.csv_service import error_log_csv, import_csv
from tests.factories import UserFactory

def post_csv(client, text, query=""):
    return client.post(
        "/api/applications/import" + query,
        data={"file": (io.BytesIO(text.encode("utf-8")), "apps.csv")},
        content_type="multipart/form-data",
    )

def test_import_route_returns_summary(auth_client):
    response = post_csv(auth_client, "company,role,status\nTCS,Dev,offer\nZoho,QA,banana\n")
    body = response.get_json()
    assert response.status_code == 200
    assert body["created"] == 1
    assert body["skipped"] == 1
    assert body["errors"][0]["row"] == 3

def test_import_route_error_log_download(auth_client):
    response = post_csv(
        auth_client,
        "company,role,status\nTCS,Dev,offer\nZoho,QA,banana\n",
        "?errors=csv",
    )
    text = response.data.decode("utf-8-sig")
    assert response.status_code == 200
    assert response.mimetype == "text/csv"
    assert "attachment" in response.headers["Content-Disposition"]
    assert response.headers["X-Created"] == "1"
    assert response.headers["X-Skipped"] == "1"
    assert text.splitlines()[0] == "row,reason,company,role,status"
    assert "Zoho" in text
    assert "TCS" not in text

def test_import_route_without_file_returns_400(auth_client):
    response = auth_client.post(
        "/api/applications/import", data={}, content_type="multipart/form-data"
    )
    assert response.status_code == 400

def test_import_route_bad_headers_returns_400(auth_client):
    response = post_csv(auth_client, "company,rolee\nTCS,Dev\n")
    assert response.status_code == 400
    assert response.get_json()["status_code"] == 400

def test_import_route_requires_login(client):
    response = client.post(
        "/api/applications/import", data={}, content_type="multipart/form-data"
    )
    assert response.status_code == 401

def test_error_log_can_be_fixed_and_reimported(app_context):
    user = UserFactory()
    summary = import_csv(user.id, b"company,role,status\nZoho,QA,banana\n")
    log = error_log_csv(summary)
    result = import_csv(user.id, log.replace("banana", "offer").encode("utf-8"))
    assert result["created"] == 1
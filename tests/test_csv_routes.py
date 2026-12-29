from tests.factories import ApplicationFactory

def test_export_route_downloads_csv(auth_client, user):
    ApplicationFactory(user=user, company="TCS")
    response = auth_client.get("/api/applications/export")
    assert response.status_code == 200
    assert response.mimetype == "text/csv"
    assert "attachment" in response.headers["Content-Disposition"]
    assert response.data.startswith(b"\xef\xbb\xbf")
    assert b"TCS" in response.data

def test_export_route_requires_login(client):
    response = client.get("/api/applications/export")
    assert response.status_code == 401
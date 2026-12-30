from tests.factories import ApplicationFactory


def test_analytics_returns_five_metrics(auth_client, user):
    ApplicationFactory(user=user)
    response = auth_client.get("/api/analytics")
    body = response.get_json()
    assert response.status_code == 200
    assert set(body) == {
        "total_applications",
        "by_status",
        "response_rate",
        "avg_days_per_status",
        "best_weekday",
    }
    assert body["total_applications"] == 1


def test_analytics_requires_login(client):
    response = client.get("/api/analytics")
    assert response.status_code == 401
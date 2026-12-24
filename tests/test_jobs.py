import pytest
import requests
from services.cache import cache
from services.jobs_service import (
    Jobsearcherror,
    JobSuggestion,
    search_jobs,
    to_suggestion,
)

URL = "/api/jobs/search?q=python&location=chennai"

@pytest.fixture(autouse=True)
def empty_cache(app_context):
    cache.clear()

def fake_job():
    return JobSuggestion("Python Developer", "Acme", "Chennai", None, None, "https://example.com")

def test_search_returns_jobs_and_uses_cache(auth_client, monkeypatch):
    calls = []
    def fake_search(keyword, location):
        calls.append(keyword)
        return [fake_job()]

    monkeypatch.setattr("api.routes.search_jobs", fake_search)
    first = auth_client.get(URL)
    second = auth_client.get(URL)
    assert first.status_code == 200
    assert first.get_json()["results"][0]["title"] == "Python Developer"
    assert second.get_json() == first.get_json()
    assert len(calls) == 1

def test_search_needs_keyword(auth_client):
    response = auth_client.get("/api/jobs/search")
    assert response.status_code == 400

def test_search_needs_login(client):
    response = client.get(URL)
    assert response.status_code == 401

def test_adzuna_failure_gives_502(auth_client, monkeypatch):
    def fake_search(keyword, location):
        raise Jobsearcherror("Could not get jobs from Adzuna")
    monkeypatch.setattr("api.routes.search_jobs", fake_search)
    response = auth_client.get(URL)
    assert response.status_code == 502
def test_missing_salary_becomes_none():
    job = to_suggestion({"title": "Tester"})
    assert job.salary_min is None
    assert job.salary_max is None
def test_timeout_raises_job_search_error(monkeypatch):
    def fake_get(*args, **kwargs):
        raise requests.Timeout()

    monkeypatch.setenv("ADZUNA_APP_ID", "dummy")
    monkeypatch.setenv("ADZUNA_APP_KEY", "dummy")
    monkeypatch.setattr("services.jobs_service.requests.get", fake_get)

    with pytest.raises(Jobsearcherror):
        search_jobs("python", "chennai")
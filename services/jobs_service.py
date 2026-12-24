import os
from dataclasses import dataclass
import requests
ADZUNA_URL = "https://api.adzuna.com/v1/api/jobs/in/search/1"
class Jobsearcherror(Exception):
    pass
@dataclass
class JobSuggestion:
    title: str
    company: str | None
    location: str | None
    salary_min: float | None
    salary_max: float | None
    url: str
def to_suggestion(item):
    return JobSuggestion(
        title=item.get("title", ""),
        company=(item.get("company") or {}).get("display_name"),
        location=(item.get("location") or {}).get("display_name"),
        salary_min=item.get("salary_min"),
        salary_max=item.get("salary_max"),
        url=item.get("redirect_url", ""),
    )
def search_jobs(keyword, location):
    app_id = os.getenv("ADZUNA_APP_ID")
    app_key = os.getenv("ADZUNA_APP_KEY")
    if not app_id or not app_key:
        raise Jobsearcherror("Adzuna keys are missing")
    params = {
        "app_id": app_id,
        "app_key": app_key,
        "what": keyword,
        "where": location,
        "results_per_page": 5,
    }
    try:
        response = requests.get(ADZUNA_URL, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
    except (requests.RequestException, ValueError):
        raise Jobsearcherror("Could not get jobs from Adzuna") from None
    return [to_suggestion(item) for item in data.get("results", [])]
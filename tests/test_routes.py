from models.job_application import jobstatus                    # status list
from tests.factories import ApplicationFactory                  # makes test jobs

NEW_JOB = {"company": "TCS", "role": "Dev"}                     # basic job data


def check_error(response, code):                                # check an error reply
    assert response.status_code == code                         # right status code
    body = response.get_json()                                  # read the JSON
    assert set(body) == {"error", "details", "status_code"}     # same three keys
    return body                                                 # give the body back


def test_post_creates_application(auth_client, user):           # create works
    response = auth_client.post("/api/applications", json=NEW_JOB)              # send job
    assert response.status_code == 201                          # created
    assert response.get_json()["user_id"] == user.id            # owner is from the token


def test_post_missing_company(auth_client):                     # no company
    body = check_error(auth_client.post("/api/applications", json={"role": "Dev"}), 400)   # rejected
    assert "company" in body["details"]                         # names the field


def test_post_blank_company(auth_client):                       # only spaces
    body = check_error(auth_client.post("/api/applications", json={**NEW_JOB, "company": "  "}), 400)   # rejected
    assert "company" in body["details"]                         # names the field


def test_post_future_date(auth_client):                         # date not allowed
    body = check_error(auth_client.post("/api/applications", json={**NEW_JOB, "applied_date": "2999-01-01"}), 400)   # rejected
    assert "applied_date" in body["details"]                    # names the field


def test_post_invalid_status(auth_client):                      # wrong status
    check_error(auth_client.post("/api/applications", json={**NEW_JOB, "status": "banana"}), 400)   # rejected


def test_post_duplicate(auth_client, user):                     # same job twice
    ApplicationFactory(user=user, **NEW_JOB)                    # already saved
    check_error(auth_client.post("/api/applications", json=NEW_JOB), 409)       # conflict


def test_get_one(auth_client, user):                            # read my job
    job = ApplicationFactory(user=user)                         # my job
    response = auth_client.get(f"/api/applications/{job.id}")   # fetch it
    assert response.get_json()["id"] == job.id                  # same job


def test_get_missing(auth_client):                              # no such id
    check_error(auth_client.get("/api/applications/999999"), 404)               # not found


def test_list_filters_by_status(auth_client, user):             # filter works
    ApplicationFactory(user=user)                               # an applied job
    offer = ApplicationFactory(user=user, status=jobstatus.OFFER)               # an offer job
    response = auth_client.get("/api/applications?status=offer")                # only offers
    assert [a["id"] for a in response.get_json()] == [offer.id]                 # just that one


def test_put_updates_status(auth_client, user):                 # update works
    job = ApplicationFactory(user=user)                         # my job
    response = auth_client.patch(f"/api/applications/{job.id}", json={"status": "interview"})   # change it
    assert response.get_json()["status"] == "interview"         # changed


def test_put_no_fields(auth_client, user):                      # nothing to change
    job = ApplicationFactory(user=user)                         # my job
    check_error(auth_client.patch(f"/api/applications/{job.id}", json={}), 400)   # rejected


def test_put_missing(auth_client):                              # no such id
    check_error(auth_client.patch("/api/applications/999999", json={"notes": "x"}), 404)   # not found


def test_delete_then_get(auth_client, user):                    # delete works
    job = ApplicationFactory(user=user)                         # my job
    url = f"/api/applications/{job.id}"                         # its address
    assert auth_client.delete(url).status_code == 204           # deleted
    check_error(auth_client.get(url), 404)                      # gone


def test_cannot_touch_others_job(auth_client):                  # owner check
    other = ApplicationFactory()                                # someone else's job
    url = f"/api/applications/{other.id}"                       # its address
    check_error(auth_client.get(url), 404)                      # can't read
    check_error(auth_client.patch(url, json={"notes": "x"}), 404) # can't change
    check_error(auth_client.delete(url), 404)                   # can't delete


def test_no_token(client):                                      # not logged in
    check_error(client.get("/api/applications"), 401)           # blocked


def test_unknown_url(client):                                   # wrong address
    check_error(client.get("/api/nothing-here"), 404)           # not found


def test_wrong_method(client):                                  # method not allowed
    check_error(client.patch("/api/applications"), 405)         # rejected
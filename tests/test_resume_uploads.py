import io                                                   # fake files kept in memory

import pytest                                               # for pytest.raises
from werkzeug.datastructures import FileStorage             # the same type Flask gives for uploads

from services.application_service import ApplicationService # the thing we are testing
from services.exception import Applicationnotfound, Invalidresumefile   # your spellings
from services.resume_services import ResumeService          # the resume helper
from tests.factories import ApplicationFactory              # one-line test data

PDF_BYTES = b"%PDF-1.4 test content"                        # starts with %PDF, so it passes the file check


@pytest.fixture
def uploads(tmp_path, monkeypatch):                         # a throwaway folder in place of the real uploads/
    monkeypatch.setattr("services.resume_services.UPLOAD_FOLDER", str(tmp_path))   # saving goes here
    monkeypatch.setattr("api.files.UPLOAD_FOLDER", str(tmp_path))                  # serving reads from here
    return tmp_path


def make_file(content, filename):                           # build a fake upload without a browser
    return FileStorage(stream=io.BytesIO(content), filename=filename)


def assert_error_shape(body, status_code):                  # every error has the same three keys
    assert set(body.keys()) == {"error", "details", "status_code"}
    assert body["status_code"] == status_code


# ---------- service: upload_resume ----------

def test_upload_attaches_file_and_skills(app_context, uploads, monkeypatch):
    monkeypatch.setattr(ResumeService, "read_skills", lambda filename: ["python", "flask"])   # fake PDF reading
    application = ApplicationFactory()
    updated = ApplicationService.upload_resume(application.id, make_file(PDF_BYTES, "cv.pdf"))
    assert updated.resume_filename.endswith("_cv.pdf")      # the original name is kept after a random prefix
    assert updated.resume_skills == "python, flask"         # saved as one text
    assert (uploads / updated.resume_filename).exists()     # the file is really in the temp folder


def test_upload_replaces_old_resume_file(app_context, uploads):
    application = ApplicationFactory()
    first = ApplicationService.upload_resume(application.id, make_file(PDF_BYTES, "one.pdf")).resume_filename
    second = ApplicationService.upload_resume(application.id, make_file(PDF_BYTES, "two.pdf")).resume_filename
    assert not (uploads / first).exists()                   # the old file was deleted
    assert (uploads / second).exists()                      # the new one is there


def test_upload_to_missing_application_saves_nothing(app_context, uploads):
    with pytest.raises(Applicationnotfound):
        ApplicationService.upload_resume(999999, make_file(PDF_BYTES, "cv.pdf"))
    assert list(uploads.iterdir()) == []                    # no orphan file was left behind


def test_upload_invalid_file_leaves_application_unchanged(app_context, uploads):
    application = ApplicationFactory()
    with pytest.raises(Invalidresumefile):
        ApplicationService.upload_resume(application.id, make_file(b"plain text", "fake.pdf"))
    assert application.resume_filename is None              # nothing was attached
    assert list(uploads.iterdir()) == []                    # and nothing was saved


def test_delete_application_removes_resume_file(app_context, uploads):
    application = ApplicationFactory()
    ApplicationService.upload_resume(application.id, make_file(PDF_BYTES, "cv.pdf"))
    ApplicationService.delete(application.id)
    assert list(uploads.iterdir()) == []                    # the file went with the application


# ---------- service: read_skills with a fake PDF reader ----------

def test_read_skills_with_mocked_pdf(uploads, monkeypatch):
    class FakePage:                                         # pretends to be one PDF page
        def extract_text(self):
            return "I know Python and Flask"

    class FakeReader:                                       # pretends to be PdfReader
        def __init__(self, path):
            self.pages = [FakePage()]

    monkeypatch.setattr("services.resume_services.PdfReader", FakeReader)   # swap in the fake
    assert ResumeService.read_skills("anything.pdf") == ["python", "flask"]


def test_read_skills_returns_empty_when_pdf_is_unreadable(uploads, monkeypatch):
    class BrokenReader:                                     # a reader that always fails
        def __init__(self, path):
            raise ValueError("broken pdf")

    monkeypatch.setattr("services.resume_services.PdfReader", BrokenReader)
    assert ResumeService.read_skills("anything.pdf") == []  # no crash, just no skills


# ---------- routes: upload, serve, limits ----------

def test_route_upload_without_file_returns_400(auth_client, user, uploads):      # no file sent
    application = ApplicationFactory(user=user)                                  # my own job
    response = auth_client.post(f"/api/applications/{application.id}/resume")    # send nothing
    assert response.status_code == 400                                           # rejected
    assert_error_shape(response.get_json(), 400)                                 # standard error


def test_route_upload_pdf_then_serve_it(auth_client, user, uploads):             # full upload
    application = ApplicationFactory(user=user)                                  # my own job
    response = auth_client.post(                                                 # send the file
        f"/api/applications/{application.id}/resume",                            # upload address
        data={"resume": (io.BytesIO(PDF_BYTES), "cv.pdf")},                      # fake PDF
        content_type="multipart/form-data",                                      # file upload type
    )                                                                            # end of request
    assert response.status_code == 200                                           # success
    name = response.get_json()["resume_filename"]                                # saved name
    assert (uploads / name).exists()                                             # file is on disk
    served = auth_client.get(f"/files/{name}")                                   # fetch the file
    assert served.status_code == 200                                             # found
    assert served.data.startswith(b"%PDF")                                       # it is the PDF
    served.close()                                                               # release the file


def test_route_serve_missing_file_returns_404(client, uploads):                  # public route
    response = client.get("/files/nothing_here.pdf")                             # no such file
    assert response.status_code == 404                                           # not found
    assert_error_shape(response.get_json(), 404)                                 # standard error


def test_route_upload_too_large_returns_413(auth_client, user, uploads):         # size limit
    application = ApplicationFactory(user=user)                                  # my own job
    big = io.BytesIO(b"%PDF" + b"0" * (6 * 1024 * 1024))                         # about 6 MB
    response = auth_client.post(                                                 # send it
        f"/api/applications/{application.id}/resume",                            # upload address
        data={"resume": (big, "big.pdf")},                                       # big file
        content_type="multipart/form-data",                                      # file upload type
    )                                                                            # end of request
    assert response.status_code == 413                                           # too large
    assert_error_shape(response.get_json(), 413)                                 # standard error
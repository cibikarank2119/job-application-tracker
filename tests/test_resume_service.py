import io                                            # fake files kept in memory
import os                                            # check whether files exist

import pytest                                        # the testing tool
from werkzeug.datastructures import FileStorage      # the same type Flask gives us for uploads
from services.exception import Invalidresumefile     # our own error
from services.resume_services import ResumeService    # the thing we are testing


@pytest.fixture
def upload_dir(tmp_path, monkeypatch):               # tmp_path = a throwaway folder pytest makes for us
    monkeypatch.setattr("services.resume_services.UPLOAD_FOLDER", str(tmp_path))   # point the service at it 
    return tmp_path                                  # every test now saves into the temp folder


def make_file(content, filename):                    # helper: builds a fake upload
    return FileStorage(stream=io.BytesIO(content), filename=filename)


def test_find_skills_matches_whole_words_only():     # "java" must not match inside "javascript"
    assert ResumeService.find_skills("I know JavaScript") == ["javascript"]


def test_find_skills_empty_text():                   # no text, no skills
    assert ResumeService.find_skills("") == []


def test_save_no_file_raises(upload_dir):            # nothing was uploaded
    with pytest.raises(Invalidresumefile):
        ResumeService.save_resume(None)


def test_save_wrong_extension_raises(upload_dir):    # a .txt file is not allowed
    with pytest.raises(Invalidresumefile):
        ResumeService.save_resume(make_file(b"%PDF-1.4 hello", "notes.txt"))


def test_save_fake_pdf_raises(upload_dir):           # named .pdf but not a real PDF inside
    with pytest.raises(Invalidresumefile):
        ResumeService.save_resume(make_file(b"just plain text", "fake.pdf"))


def test_save_valid_pdf_bytes(upload_dir):           # starts with %PDF, so it passes the check
    name = ResumeService.save_resume(make_file(b"%PDF-1.4 test", "cv.pdf"))
    assert name.endswith("_cv.pdf")                  # the original name is kept after a random prefix
    assert os.path.exists(os.path.join(upload_dir, name))   # and the file is really on disk


def test_save_blocks_path_tricks(upload_dir):        # a name like ../../evil.pdf must stay inside the folder
    name = ResumeService.save_resume(make_file(b"%PDF-1.4 test", "../../evil.pdf"))
    assert ".." not in name                          # the dangerous part is removed
    assert os.path.exists(os.path.join(upload_dir, name))


def test_delete_resume_removes_file(upload_dir):     # save, then delete
    name = ResumeService.save_resume(make_file(b"%PDF-1.4 test", "cv.pdf"))
    ResumeService.delete_resume(name)
    assert not os.path.exists(os.path.join(upload_dir, name))   # the file is gone


def test_delete_resume_none_is_safe(upload_dir):     # an application with no resume
    ResumeService.delete_resume(None)                # must not crash
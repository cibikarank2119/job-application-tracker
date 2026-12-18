from flask import Blueprint, send_from_directory       # Flask tools for sending a file

from services.resume_services import UPLOAD_FOLDER      # the one place that knows the folder path

files = Blueprint("files", __name__)                   # a second group of routes, named "files"


@files.get("/files/<filename>")                        # GET /files/abc123_resume.pdf
def serve_file(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)   # a missing file raises 404, and errors.py answers it
import os                                              # work with folders and files
import re                                              # search text with patterns
import uuid                                            # make random unique ids

from PyPDF2 import PdfReader                           # reads text out of a PDF
from werkzeug.utils import secure_filename             # cleans a file name

from services.exception import Invalidresumefile       # our own error for bad files
from services.logger import get_logger                 # our logger

logger = get_logger()                                  # one logger for this file

# the project folder + "uploads", built from this file's own location
UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "uploads")

# the skill words we search for (all small letters)
SKILLS = [
    "python", "java", "javascript", "typescript", "html", "css",
    "react", "node", "express", "flask", "django",
    "sql", "postgresql", "mysql", "mongodb",
    "git", "docker", "aws", "linux", "pytest",
]


class ResumeService:                                   # all resume file work in one place

    @staticmethod
    def save_resume(file):                             # "file" is the upload from the request
        if file is None or not file.filename:          # nothing was sent
            raise Invalidresumefile("No file was uploaded")

        original = secure_filename(file.filename)      # remove dangerous characters from the name
        if not original.lower().endswith(".pdf"):      # only .pdf names are allowed
            raise Invalidresumefile("Only PDF files are allowed")

        header = file.stream.read(5)                   # read the first 5 bytes of the file
        file.stream.seek(0)                            # go back to the start so saving works
        if not header.startswith(b"%PDF"):             # every real PDF starts with these bytes
            raise Invalidresumefile("The file is not a real PDF")

        stored_name = f"{uuid.uuid4().hex}_{original}"           # random prefix, so names never clash
        os.makedirs(UPLOAD_FOLDER, exist_ok=True)                # create uploads/ if it is missing
        file.save(os.path.join(UPLOAD_FOLDER, stored_name))      # write the file to disk
        logger.info("Resume saved: %s", stored_name)
        return stored_name                                       # only the NAME goes to the database

    @staticmethod
    def find_skills(text):                             # pure function: text in, skill list out
        text = text.lower()                            # compare in small letters
        found = []                                     # skills we find go here
        for skill in SKILLS:                           # check each skill word
            if re.search(r"\b" + re.escape(skill) + r"\b", text):   # whole word only
                found.append(skill)                    # "java" will not match inside "javascript"
        return found

    @staticmethod
    def read_skills(filename):                         # read a saved PDF and return its skills
        path = os.path.join(UPLOAD_FOLDER, os.path.basename(filename))   # basename blocks ../ tricks
        try:
            reader = PdfReader(path)                   # open the PDF
            text = " ".join((page.extract_text() or "") for page in reader.pages)   # join every page's text
        except Exception:                              # a broken or locked PDF must not crash the upload
            logger.warning("Could not read PDF text: %s", filename)
            return []
        return ResumeService.find_skills(text)

    @staticmethod
    def delete_resume(filename):                       # remove a saved file
        if not filename:                               # the application never had a resume
            return
        path = os.path.join(UPLOAD_FOLDER, os.path.basename(filename))
        if os.path.exists(path):                       # only delete if it is really there
            os.remove(path)
            logger.info("Resume deleted: %s", filename)
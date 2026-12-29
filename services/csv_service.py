import csv
import io
from datetime import date
from models.job_application import jobstatus
from services.application_service import ApplicationService
from services.exception import Applicationnotfound, Duplicateapplication, Invalidcsvfile
from models.job_application import JobApplication
from services.exception import Invalidcsvfile
COLUMNS = ["id", "company", "role", "status", "applied_date", "notes"]
FORMULA_STARTS = ("=", "+", "-", "@", "\t", "\r")

def safe_cell(value):
    text = "" if value is None else str(value)
    if text.startswith(FORMULA_STARTS):
        return "'" + text
    return text

def export_csv(user_id):
    applications = (
        JobApplication.query.filter_by(user_id=user_id)
        .order_by(JobApplication.id)
        .all()
    )
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(COLUMNS)
    for application in applications:
        writer.writerow([
            application.id,
            safe_cell(application.company),
            safe_cell(application.role),
            application.status.value,
            application.applied_date.isoformat(),
            safe_cell(application.notes),
        ])
    return buffer.getvalue()
MAX_ROWS = 1000
IGNORED_COLUMNS = {"row", "reason"}
ALLOWED_COLUMNS = set(COLUMNS) | IGNORED_COLUMNS

def read_csv(raw):
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise Invalidcsvfile("The file must be saved as CSV UTF-8")
    rows = list(csv.reader(io.StringIO(text)))
    if not rows or not any(cell.strip() for cell in rows[0]):
        raise Invalidcsvfile("The file is empty or has no header row")
    headers = [cell.strip().lower() for cell in rows[0]]
    if len(set(headers)) != len(headers):
        raise Invalidcsvfile("The header row has repeated column names")
    unknown = [name for name in headers if name not in ALLOWED_COLUMNS]
    if unknown:
        raise Invalidcsvfile(
            f"Unknown columns: {', '.join(unknown)}. Allowed: {', '.join(COLUMNS)}"
        )
    if "id" not in headers and not {"company", "role"} <= set(headers):
        raise Invalidcsvfile("The file needs an 'id' column, or both 'company' and 'role' columns")
    data_rows = rows[1:]
    if len(data_rows) > MAX_ROWS:
        raise Invalidcsvfile(f"Too many rows (maximum {MAX_ROWS})")
    result = []
    for number, cells in enumerate(data_rows, start=2):
        if not any(cell.strip() for cell in cells):
            continue
        padded = cells + [""] * (len(headers) - len(cells))
        result.append((number, dict(zip(headers, padded))))
    return headers, result
def clean_cell(value):
    text = value.strip()
    if len(text) > 1 and text[0] == "'" and text[1] in FORMULA_STARTS:
        return text[1:]
    return text

def apply_row(user_id, data):
    values = {key: clean_cell(value) for key, value in data.items()}
    fields = {}
    for key in ("company", "role", "notes"):
        if values.get(key):
            fields[key] = values[key]
    if len(fields.get("company", "")) > 100 or len(fields.get("role", "")) > 100:
        raise ValueError("company and role must be 100 characters or less")
    if values.get("status"):
        status = values["status"].lower()
        allowed = [item.value for item in jobstatus]
        if status not in allowed:
            raise ValueError(f"status must be one of: {', '.join(allowed)}")
        fields["status"] = status
    if values.get("applied_date"):
        try:
            parsed = date.fromisoformat(values["applied_date"])
        except ValueError:
            raise ValueError("applied_date must look like 2026-12-20")
        if parsed > date.today():
            raise ValueError("applied_date cannot be in the future")
        fields["applied_date"] = parsed
    application_id = values.get("id", "")
    if application_id:
        if not application_id.isdigit():
            raise ValueError("id must be a whole number")
        application = ApplicationService.get(int(application_id))
        if application.user_id != user_id:
            raise Applicationnotfound(int(application_id))
        if not fields:
            raise ValueError("There is nothing to update in this row")
        ApplicationService.update(application.id, **fields)
        return "updated"
    if not fields.get("company") or not fields.get("role"):
        raise ValueError("company and role are required for a new application")
    ApplicationService.create(user_id=user_id, **fields)
    return "created"

def import_csv(user_id, raw):
    headers, rows = read_csv(raw)
    summary = {"created": 0, "updated": 0, "skipped": 0, "errors": [], "headers": headers}
    for number, data in rows:
        try:
            outcome = apply_row(user_id, data)
        except Applicationnotfound:
            reason = "No application with this id was found"
        except Duplicateapplication as error:
            reason = str(error)
        except ValueError as error:
            reason = str(error)
        else:
            summary[outcome] += 1
            continue
        summary["skipped"] += 1
        summary["errors"].append({"row": number, "reason": reason, "data": data})
    return summary

def error_log_csv(summary):
    data_headers = [name for name in summary["headers"] if name not in IGNORED_COLUMNS]
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["row", "reason"] + data_headers)
    for error in summary["errors"]:
        writer.writerow(
            [error["row"], error["reason"]]
            + [safe_cell(error["data"].get(name, "")) for name in data_headers]
        )
    return buffer.getvalue()
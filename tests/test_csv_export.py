import csv
import io
from services.csv_service import COLUMNS, export_csv
from tests.factories import ApplicationFactory, UserFactory

def parse(text):
    return list(csv.DictReader(io.StringIO(text)))

def test_export_has_header_and_only_my_rows(app_context):
    mine = ApplicationFactory(company="TCS")
    ApplicationFactory(company="Other")
    rows = parse(export_csv(mine.user_id))
    assert list(rows[0].keys()) == COLUMNS
    assert [row["company"] for row in rows] == ["TCS"]

def test_export_neutralises_formulas(app_context):
    application = ApplicationFactory(company='=HYPERLINK("http://example.com")')
    rows = parse(export_csv(application.user_id))
    assert rows[0]["company"].startswith("'=")

def test_export_with_no_applications_is_header_only(app_context):
    user = UserFactory()
    assert export_csv(user.id).strip() == ",".join(COLUMNS)
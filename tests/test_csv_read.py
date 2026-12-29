import pytest
from services.csv_service import read_csv
from services.exception import Invalidcsvfile

def test_reads_rows_with_line_numbers():
    headers, rows = read_csv(b"company,role\nTCS,Dev\nZoho,QA\n")
    assert headers == ["company", "role"]
    assert rows == [
        (2, {"company": "TCS", "role": "Dev"}),
        (3, {"company": "Zoho", "role": "QA"}),
    ]

def test_accepts_bom_and_capital_headers():
    headers, rows = read_csv("\ufeffID,Status\n5,offer\n".encode("utf-8"))
    assert headers == ["id", "status"]
    assert rows[0][1]["id"] == "5"

def test_skips_blank_lines():
    _, rows = read_csv(b"company,role\n\nTCS,Dev\n,\n")
    assert len(rows) == 1

@pytest.mark.parametrize(
    "raw",
    [
        b"",
        b"\n\n",
        b"company,company,role\nA,B,C\n",
        b"company,rolee\nA,B\n",
        b"company,notes\nA,B\n",
        b"\xff\xfe\x00bad",
    ],
)
def test_bad_files_are_rejected(raw):
    with pytest.raises(Invalidcsvfile):
        read_csv(raw)
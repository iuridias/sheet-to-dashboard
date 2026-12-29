import io
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook

from backend.main import app
from backend.reports import TEXTS

client = TestClient(app)
PUBLIC = Path(__file__).parent.parent / "frontend/public"
MAPPING = json.dumps({"date": 0, "order_id": 1, "category": 2, "amount": 3})


def post(path: str, content: bytes, name="sales.csv", **data):
    return client.post(path, files={"file": (name, content)}, data=data)


@pytest.mark.parametrize("name", ["sample-sales.xlsx", "vendas-exemplo.xlsx"])
def test_sample_files(name):
    body = post("/api/analyze", (PUBLIC / name).read_bytes(), name).json()
    assert body["status"] == "ready"
    assert (body["total_rows"], body["valid_rows"]) == (512, 500)
    assert body["problem_counts"] == {"invalid_date": 5, "missing_value": 4, "duplicate": 3}
    assert body["date_order"] == "dmy"
    summary = body["summary"]
    for group in ("months", "categories"):
        assert sum(p["revenue"] for p in summary[group]) == pytest.approx(summary["revenue"])


def test_unknown_columns_ask_for_a_mapping():
    content = b"When,Order,Type,Amount\n2026-01-01,1,Shoes,10"
    body = post("/api/analyze", content).json()
    assert body["status"] == "needs_mapping"
    assert body["mapping"] == {"order_id": 1, "amount": 3}
    assert post("/api/analyze", content, mapping=MAPPING).json()["valid_rows"] == 1


@pytest.mark.parametrize(
    "mapping",
    ["x", "[]", "{}", '{"date":0,"order_id":0,"category":2,"amount":3}', '{"date":0,"order_id":1,"category":2,"amount":9}'],
)
def test_bad_mapping(mapping):
    assert post("/api/analyze", b"A,B,C,D\n1,2,3,4", mapping=mapping).status_code == 422


def test_file_without_valid_rows():
    content = b"Date,Order ID,Category,Amount\nx,1,Shoes,10"
    body = post("/api/analyze", content).json()
    assert (body["valid_rows"], body["summary"]) == (0, None)
    assert post("/api/report", content, mapping=MAPPING, format="pdf").status_code == 422


def test_file_error_has_a_code_and_a_message():
    response = post("/api/analyze", b"x", "a.txt")
    assert response.status_code == 422
    assert response.json()["detail"] == {"code": "wrong_type", "message": "Use a .csv or .xlsx file."}


def test_excel_report_keeps_formulas_as_text():
    content = b'Date,Order ID,Category,Amount\n2026-01-01,1,=1+1,10.50\nbad,2,"=HYPERLINK(""x"")",1\n'
    response = post("/api/report", content, mapping=MAPPING, format="xlsx", currency="BRL")
    workbook = load_workbook(io.BytesIO(response.content))
    assert workbook.sheetnames == ["Sales overview", "Valid sales", "Problems"]
    assert workbook["Sales overview"]["B4"].value == 10.5
    category = workbook["Valid sales"]["C2"]
    assert (category.value, category.data_type) == ("=1+1", "s")
    assert workbook["Problems"]["A2"].value == 3


def test_excel_report_in_portuguese():
    content = b"Date,Order ID,Category,Amount\n2026-02-01,1,A,10\n,2,A,1\n"
    response = post("/api/report", content, mapping=MAPPING, format="xlsx", language="pt")
    assert 'filename="relatorio-de-vendas.xlsx"' in response.headers["content-disposition"]
    workbook = load_workbook(io.BytesIO(response.content))
    assert workbook.sheetnames == ["Resumo das vendas", "Vendas válidas", "Problemas"]
    assert workbook["Resumo das vendas"]["A9"].value == "fev 2026"
    assert workbook["Problemas"]["D2"].value == "Campo vazio"


def test_money_format():
    assert TEXTS["en"].money(-1234.5, "USD") == "-$1,234.50"
    assert TEXTS["pt"].money(1234.5, "BRL") == "R$ 1.234,50"


@pytest.mark.parametrize("language", ["en", "pt"])
@pytest.mark.parametrize("currency", ["USD", "BRL", "EUR"])
def test_pdf_report(currency, language):
    content = "Date,Order ID,Category,Amount\n2026-01-01,1,Calçados 靴 with a very long category name,10\n".encode()
    response = post("/api/report", content, mapping=MAPPING, format="pdf", currency=currency, language=language)
    assert response.status_code == 200
    assert response.content.startswith(b"%PDF")

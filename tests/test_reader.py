import io

import pytest
from openpyxl import Workbook

from backend import reader
from backend.reader import FileError, read_table


def xlsx(*rows) -> bytes:
    workbook = Workbook()
    for row in rows:
        workbook.active.append(row)
    output = io.BytesIO()
    workbook.save(output)
    return output.getvalue()


@pytest.mark.parametrize("delimiter", [",", ";", "\t", "|"])
def test_csv_delimiters(delimiter):
    text = delimiter.join(["Date", "Amount"]) + "\n" + delimiter.join(["2026-01-01", "10"])
    assert read_table("a.csv", text.encode()) == (["Date", "Amount"], [(2, ["2026-01-01", "10"])])


def test_csv_encodings():
    for encoding in ("utf-8", "utf-8-sig", "cp1252"):
        assert read_table("a.csv", "Preço\n1".encode(encoding))[0] == ["Preço"]


def test_blank_rows_keep_the_spreadsheet_numbers():
    _, rows = read_table("a.csv", b"\nA,B\n1,2\n\n,\n3,4\n")
    assert rows == [(3, ["1", "2"]), (6, ["3", "4"])]
    _, rows = read_table("a.xlsx", xlsx(["A"], [1], [None], [2]))
    assert rows == [(2, [1]), (4, [2])]


def test_short_and_long_rows_fit_the_header():
    _, rows = read_table("a.csv", b"A,B\n1\n1,2,3\n")
    assert rows == [(2, ["1", None]), (3, ["1", "2"])]


def test_unnamed_column_gets_a_name():
    assert read_table("a.csv", b"A,,C\n1,2,3")[0] == ["A", "Column 2", "C"]


@pytest.mark.parametrize(
    ("name", "content", "message"),
    [
        ("a.csv", b"", "empty"),
        ("a.csv", b"\n\n", "no data"),
        ("a.csv", b"A,B\n", "no rows"),
        ("a.xls", b"x", "Old .xls"),
        ("a.txt", b"x", ".csv or .xlsx"),
        ("a.xlsx", b"not a zip", "could not be read"),
        ("a.csv", b"x" * (reader.MAX_FILE_BYTES + 1), "4 MB"),
    ],
)
def test_file_errors(name, content, message):
    with pytest.raises(FileError, match=message):
        read_table(name, content)


def test_row_limit(monkeypatch):
    monkeypatch.setattr(reader, "MAX_ROWS", 2)
    assert len(read_table("a.csv", b"A\n1\n2")[1]) == 2
    with pytest.raises(FileError, match="more than"):
        read_table("a.csv", b"A\n1\n2\n3")


def test_zip_bomb_is_refused(monkeypatch):
    monkeypatch.setattr(reader, "MAX_UNZIPPED_BYTES", 100)
    with pytest.raises(FileError, match="too large"):
        read_table("a.xlsx", xlsx(["A"], [1]))

"""Turns an uploaded CSV or Excel file into a list of numbered rows."""

import csv
import io
import zipfile
from datetime import date, datetime
from pathlib import PurePath

from openpyxl import load_workbook

MAX_FILE_BYTES = 4 * 1024 * 1024
MAX_UNZIPPED_BYTES = 80 * 1024 * 1024
MAX_ROWS = 50_000
MAX_COLUMNS = 60

Cell = str | int | float | datetime | date | None
# The number is the one the person sees in their spreadsheet program.
NumberedRow = tuple[int, list[Cell]]


class FileError(Exception):
    """A problem with the file that the person can fix.

    The screens translate the code. The message is for people using the API.
    """

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def is_blank(value: Cell) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


def read_table(filename: str, content: bytes) -> tuple[list[str], list[NumberedRow]]:
    """Return the header and the non-blank rows below it."""
    if not content:
        raise FileError("empty_file", "The file is empty.")
    if len(content) > MAX_FILE_BYTES:
        raise FileError("file_too_large", "The file is larger than 4 MB.")

    extension = PurePath(filename).suffix.lower()
    if extension == ".csv":
        rows = _read_csv(content)
    elif extension == ".xlsx":
        rows = _read_xlsx(content)
    elif extension == ".xls":
        raise FileError("old_excel", "Old .xls files are not supported. Save it as .xlsx or .csv.")
    else:
        raise FileError("wrong_type", "Use a .csv or .xlsx file.")

    if not rows:
        raise FileError("no_data", "The file has no data.")

    _, header = rows[0]
    while header and is_blank(header[-1]):
        header = header[:-1]
    if len(header) > MAX_COLUMNS:
        raise FileError("too_many_columns", f"The file has more than {MAX_COLUMNS} columns.")
    if len(rows) == 1:
        raise FileError("no_rows", "The file has a header but no rows.")

    names = [f"#{i + 1}" if is_blank(c) else str(c).strip() for i, c in enumerate(header)]
    width = len(names)
    return names, [(number, (cells + [None] * width)[:width]) for number, cells in rows[1:]]


def _collect(source) -> list[NumberedRow]:
    rows: list[NumberedRow] = []
    for number, cells in enumerate(source, start=1):
        cells = list(cells)
        if all(is_blank(c) for c in cells):
            continue
        rows.append((number, cells))
        if len(rows) > MAX_ROWS + 1:
            raise FileError("too_many_rows", f"The file has more than {MAX_ROWS:,} rows.")
    return rows


def _read_csv(content: bytes) -> list[NumberedRow]:
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = content.decode("cp1252", errors="replace")

    first_line = next((line for line in text.splitlines() if line.strip()), "")
    delimiter = max(",;\t|", key=first_line.count)
    try:
        return _collect(csv.reader(io.StringIO(text, newline=""), delimiter=delimiter))
    except csv.Error as error:
        raise FileError("unreadable_csv", "This CSV could not be read.") from error


def _read_xlsx(content: bytes) -> list[NumberedRow]:
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as package:
            if sum(item.file_size for item in package.infolist()) > MAX_UNZIPPED_BYTES:
                raise FileError("excel_too_large", "This Excel file is too large when opened.")
        workbook = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
        try:
            sheet = workbook.worksheets[0]
            # Some programs save a wrong size in the file, so it is measured again.
            sheet.reset_dimensions()
            return _collect(sheet.iter_rows(values_only=True))
        finally:
            workbook.close()
    except FileError:
        raise
    except Exception as error:
        raise FileError(
            "unreadable_excel", "This Excel file could not be read. It may be damaged or protected."
        ) from error

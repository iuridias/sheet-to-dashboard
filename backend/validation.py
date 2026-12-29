"""Finds the needed columns and checks every row."""

import re
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Literal

from .reader import Cell, NumberedRow, is_blank

FIELDS = ("date", "order_id", "category", "amount")
Mapping = dict[str, int]
DateOrder = Literal["dmy", "mdy"]

ALIASES = {
    "date": ("date", "order date", "sale date", "data", "data da venda", "data do pedido"),
    "order_id": ("order id", "order", "order number", "id", "pedido", "numero do pedido", "id do pedido"),
    "category": ("category", "product category", "department", "categoria", "departamento"),
    "amount": ("amount", "total", "value", "price", "revenue", "valor", "valor total", "preco"),
}

INVALID_DATE = "invalid_date"
INVALID_AMOUNT = "invalid_amount"
MISSING_VALUE = "missing_value"
DUPLICATE = "duplicate"


@dataclass(frozen=True)
class Sale:
    date: date
    order_id: str
    category: str
    amount: Decimal


@dataclass(frozen=True)
class Problem:
    row: int
    column: str
    value: str
    type: str


@dataclass(frozen=True)
class Result:
    sales: list[Sale]
    problems: list[Problem]
    date_order: DateOrder


def _plain(name: str) -> str:
    without_accents = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub(r"[\s_\-./#]+", " ", without_accents).strip().lower()


def guess_mapping(header: list[str]) -> Mapping:
    """Match column names to fields. Fields without a clear match are left out."""
    names = [_plain(name) for name in header]
    mapping: Mapping = {}
    for field, aliases in ALIASES.items():
        for alias in aliases:
            if alias in names:
                mapping[field] = names.index(alias)
                break
    return mapping


_NUMERIC_DATE = re.compile(r"^(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{4})(?:[ T].*)?$")
_ISO_DATE = re.compile(r"^(\d{4})[/\-](\d{1,2})[/\-](\d{1,2})(?:[ T].*)?$")


def detect_date_order(values: Iterable[Cell]) -> DateOrder:
    """Decide between 31/12 and 12/31 by looking at the whole column."""
    day_first = month_first = 0
    for value in values:
        match = _NUMERIC_DATE.match(value.strip()) if isinstance(value, str) else None
        if match:
            first, second = int(match[1]), int(match[2])
            day_first += first > 12 >= second
            month_first += second > 12 >= first
    return "mdy" if month_first > day_first else "dmy"


def parse_date(value: Cell, order: DateOrder) -> date | None:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if not isinstance(value, str):
        return None
    text = value.strip()
    if match := _ISO_DATE.match(text):
        year, month, day = map(int, match.groups())
    elif match := _NUMERIC_DATE.match(text):
        first, second, year = map(int, match.groups())
        day, month = (first, second) if order == "dmy" else (second, first)
    else:
        return None
    try:
        return date(year, month, day)
    except ValueError:
        return None


def uses_decimal_comma(values: Iterable[Cell]) -> bool:
    """Tell 1.234,50 from 1,234.50 by looking at the whole column."""
    comma = dot = 0
    for value in values:
        if isinstance(value, str):
            comma += bool(re.search(r",\d{1,2}\D*$", value))
            dot += bool(re.search(r"\.\d{1,2}\D*$", value))
    return comma > dot


def parse_amount(value: Cell, decimal_comma: bool) -> Decimal | None:
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        return None
    text = str(value)
    if isinstance(value, str):
        text = re.sub(r"\s|R\$|US\$|[$€£]", "", text)
        thousands, decimal = (".", ",") if decimal_comma else (",", ".")
        whole = rf"(?:\d+|\d{{1,3}}(?:{re.escape(thousands)}\d{{3}})+)"
        if not re.fullmatch(rf"-?{whole}(?:{re.escape(decimal)}\d+)?", text, re.ASCII):
            return None
        text = text.replace(thousands, "").replace(decimal, ".")
    try:
        amount = Decimal(text)
    except InvalidOperation:
        return None
    return amount if amount.is_finite() and abs(amount) < Decimal("1e12") else None


def _text(value: Cell) -> str:
    # Excel stores the order 1187 as 1187.0 in some files.
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return "" if value is None else str(value).strip()


def validate(
    header: list[str],
    rows: list[NumberedRow],
    mapping: Mapping,
    date_order: DateOrder | None = None,
) -> Result:
    """Split the rows into valid sales and problems.

    When an order appears more than once, the first valid row is kept.
    """
    order = date_order or detect_date_order(cells[mapping["date"]] for _, cells in rows)
    decimal_comma = uses_decimal_comma(cells[mapping["amount"]] for _, cells in rows)
    sales: list[Sale] = []
    problems: list[Problem] = []
    seen: set[str] = set()

    for number, cells in rows:
        values = {field: cells[mapping[field]] for field in FIELDS}
        found: list[Problem] = []

        def report(field: str, kind: str) -> None:
            found.append(Problem(number, header[mapping[field]], _text(values[field])[:80], kind))

        for field in FIELDS:
            if is_blank(values[field]):
                report(field, MISSING_VALUE)

        sold_on = parse_date(values["date"], order)
        if sold_on is None and not is_blank(values["date"]):
            report("date", INVALID_DATE)

        amount = parse_amount(values["amount"], decimal_comma)
        if amount is None and not is_blank(values["amount"]):
            report("amount", INVALID_AMOUNT)

        order_id = _text(values["order_id"])
        if not found and order_id in seen:
            report("order_id", DUPLICATE)

        if found:
            problems += found
        else:
            seen.add(order_id)
            sales.append(Sale(sold_on, order_id, _text(values["category"]), amount))

    return Result(sales, problems, order)

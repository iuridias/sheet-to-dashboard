from datetime import date, datetime
from decimal import Decimal

import pytest

from backend.validation import detect_date_order, guess_mapping, parse_amount, parse_date, uses_decimal_comma, validate

HEADER = ["Date", "Order ID", "Category", "Amount"]
MAPPING = {"date": 0, "order_id": 1, "category": 2, "amount": 3}


def check(*rows, **options):
    return validate(HEADER, list(enumerate(map(list, rows), start=2)), MAPPING, **options)


def kinds(result):
    return [(p.row, p.column, p.type) for p in result.problems]


def test_guess_mapping():
    assert guess_mapping(HEADER) == MAPPING
    assert guess_mapping(["Valor", "Categoria", "Número do pedido", "Data da venda"]) == {
        "amount": 0, "category": 1, "order_id": 2, "date": 3,
    }
    assert guess_mapping(["order_id", "Something"]) == {"order_id": 0}


def test_date_order_comes_from_the_column():
    assert detect_date_order(["01/02/2026", "31/01/2026"]) == "dmy"
    assert detect_date_order(["01/02/2026", "01/31/2026"]) == "mdy"
    assert detect_date_order(["01/02/2026"]) == "dmy"


@pytest.mark.parametrize(
    ("value", "order", "expected"),
    [
        ("2026-03-04", "mdy", date(2026, 3, 4)),
        ("2026-03-04 10:30", "dmy", date(2026, 3, 4)),
        ("03/04/2026", "dmy", date(2026, 4, 3)),
        ("03/04/2026", "mdy", date(2026, 3, 4)),
        (datetime(2026, 3, 4, 10), "dmy", date(2026, 3, 4)),
        ("31/02/2026", "dmy", None),
        ("soon", "dmy", None),
        (46000, "dmy", None),
    ],
)
def test_parse_date(value, order, expected):
    assert parse_date(value, order) == expected


@pytest.mark.parametrize(
    ("value", "comma", "expected"),
    [
        ("$1,234.50", False, "1234.50"),
        ("R$ 1.234,50", True, "1234.50"),
        ("1,234", False, "1234"),
        ("1.234", True, "1234"),
        ("-15.00", False, "-15.00"),
        (19.9, False, "19.9"),
        (0, False, "0"),
        ("12abc", False, None),
        ("1,23,4", False, None),
        ("nan", False, None),
        (float("inf"), False, None),
        (True, False, None),
    ],
)
def test_parse_amount(value, comma, expected):
    assert parse_amount(value, comma) == (None if expected is None else Decimal(expected))


def test_decimal_comma_comes_from_the_column():
    assert uses_decimal_comma(["1.234", "10,50"])
    assert not uses_decimal_comma(["1,234", "10.50"])


def test_valid_rows():
    result = check(["2026-01-05", "A-1", " Shoes ", "10.50"], ["2026-01-06", 2.0, "Shoes", 5])
    assert result.problems == []
    assert [(s.order_id, s.category, s.amount) for s in result.sales] == [
        ("A-1", "Shoes", Decimal("10.50")), ("2", "Shoes", Decimal("5")),
    ]


def test_problems_point_to_row_and_column():
    result = check(
        ["31/02/2026", "A-1", "Shoes", "10"],
        ["01/02/2026", "A-2", "Shoes", " "],
        ["01/02/2026", "A-3", "Shoes", "ten"],
    )
    assert result.sales == []
    assert kinds(result) == [(2, "Date", "invalid_date"), (3, "Amount", "missing_value"), (4, "Amount", "invalid_amount")]


def test_one_row_can_have_two_problems():
    assert kinds(check(["x", "A-1", None, "10"])) == [(2, "Category", "missing_value"), (2, "Date", "invalid_date")]


def test_first_valid_row_of_a_repeated_order_is_kept():
    result = check(
        ["bad", "A-1", "Shoes", "1"],
        ["2026-01-01", "A-1", "Shoes", "2"],
        ["2026-01-01", "A-1", "Shoes", "3"],
    )
    assert [s.amount for s in result.sales] == [Decimal("2")]
    assert kinds(result) == [(2, "Date", "invalid_date"), (4, "Order ID", "duplicate")]


def test_chosen_date_order_wins():
    assert check(["03/04/2026", "A-1", "Shoes", "1"], date_order="mdy").sales[0].date == date(2026, 3, 4)

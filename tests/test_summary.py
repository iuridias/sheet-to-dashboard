from datetime import date
from decimal import Decimal

from backend.summary import summarize
from backend.validation import Sale


def sale(day: str, category: str, amount: str) -> Sale:
    return Sale(date.fromisoformat(day), "A", category, Decimal(amount))


def test_no_sales():
    assert summarize([]) is None


def test_totals_are_exact():
    summary = summarize([sale("2026-01-01", "A", "0.10")] * 3)
    assert (summary["revenue"], summary["orders"], summary["average_order"]) == (0.3, 3, 0.1)


def test_months_without_sales_are_zero():
    summary = summarize([sale("2026-03-01", "A", "5"), sale("2025-12-31", "A", "7")])
    assert [(m["label"], m["revenue"]) for m in summary["months"]] == [
        ("2025-12", 7.0), ("2026-01", 0.0), ("2026-02", 0.0), ("2026-03", 5.0),
    ]


def test_only_the_last_24_months_are_shown():
    summary = summarize([sale("1926-01-01", "A", "1"), sale("2026-01-01", "A", "2")])
    assert len(summary["months"]) == 24
    assert summary["months_hidden"] == 1201 - 24
    assert summary["revenue"] == 3.0


def test_categories_ignore_case_and_group_the_small_ones():
    sales = [sale("2026-01-01", f"C{i}", str(100 - i)) for i in range(9)]
    sales.append(sale("2026-01-01", "c0", "1"))
    summary = summarize(sales)
    categories = summary["categories"]
    assert categories[0] == {"label": "C0", "revenue": 101.0}
    assert len(categories) == 7
    assert (summary["other_categories"], summary["other_revenue"]) == (2, 185.0)

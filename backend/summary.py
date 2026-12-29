"""Calculates the dashboard numbers from the valid sales."""

from decimal import ROUND_HALF_UP, Decimal
from typing import TypedDict

import pandas as pd

from .validation import Sale

MAX_MONTHS = 24
MAX_CATEGORIES = 7


class Point(TypedDict):
    label: str
    revenue: float


class Summary(TypedDict):
    revenue: float
    orders: int
    average_order: float
    first_date: str
    last_date: str
    months: list[Point]
    months_hidden: int
    categories: list[Point]
    other_categories: int
    other_revenue: float


def money(value: Decimal) -> float:
    return float(value.quantize(Decimal("0.01"), ROUND_HALF_UP))


def summarize(sales: list[Sale]) -> Summary | None:
    if not sales:
        return None
    # Amounts stay as Decimal so that cents add up exactly.
    table = pd.DataFrame(
        {
            "month": [f"{s.date:%Y-%m}" for s in sales],
            "category": [s.category for s in sales],
            "amount": [s.amount for s in sales],
        }
    )
    total = sum(table["amount"], Decimal(0))
    dates = [s.date for s in sales]

    by_month = table.groupby("month")["amount"].agg(lambda x: sum(x, Decimal(0)))
    # Months without sales appear as zero instead of disappearing.
    every_month = pd.period_range(f"{min(dates):%Y-%m}", f"{max(dates):%Y-%m}", freq="M").astype(str)
    shown = every_month[-MAX_MONTHS:]

    # "shoes" and "Shoes" are the same category, shown as first written.
    by_category = (
        table.assign(key=table["category"].str.casefold())
        .groupby("key", sort=False)
        .agg(label=("category", "first"), amount=("amount", lambda x: sum(x, Decimal(0))))
        .sort_values("amount", ascending=False, kind="stable")
    )
    categories: list[Point] = [
        {"label": row.label, "revenue": money(row.amount)}
        for row in by_category.head(MAX_CATEGORIES).itertuples()
    ]
    rest = by_category["amount"].iloc[MAX_CATEGORIES:]

    return {
        "revenue": money(total),
        "orders": len(sales),
        "average_order": money(total / len(sales)),
        "first_date": min(dates).isoformat(),
        "last_date": max(dates).isoformat(),
        "months": [{"label": m, "revenue": money(by_month.get(m, Decimal(0)))} for m in shown],
        "months_hidden": len(every_month) - len(shown),
        "categories": categories,
        "other_categories": len(rest),
        "other_revenue": money(sum(rest, Decimal(0))),
    }

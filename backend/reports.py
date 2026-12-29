"""Builds the Excel and PDF reports."""

import io
from datetime import date

from fpdf import FPDF
from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell
from openpyxl.styles import Font

from .summary import Point, Summary
from .validation import Problem, Sale

SYMBOLS = {"USD": "$", "BRL": "R$", "EUR": "€"}
PROBLEM_NAMES = {
    "invalid_date": "Invalid date",
    "invalid_amount": "Invalid amount",
    "missing_value": "Missing value",
    "duplicate": "Duplicate",
}


def format_money(value: float, currency: str) -> str:
    return f"{'-' if value < 0 else ''}{SYMBOLS[currency]}{abs(value):,.2f}"


def month_name(label: str) -> str:
    return f"{date.fromisoformat(label + '-01'):%b %Y}"


def build_xlsx(summary: Summary, sales: list[Sale], problems: list[Problem], currency: str) -> bytes:
    workbook = Workbook(write_only=True)
    money_format = f'"{SYMBOLS[currency]}"#,##0.00'

    def add_sheet(title: str, widths: list[int]):
        sheet = workbook.create_sheet(title)
        for letter, width in zip("ABCDEF", widths):
            sheet.column_dimensions[letter].width = width
        return sheet

    def cell(sheet, value, style: str | None = None):
        item = WriteOnlyCell(sheet, value=value)
        if isinstance(value, str):
            # Text from the upload must never run as a formula.
            item.data_type = "s"
        if style == "bold":
            item.font = Font(bold=True)
        elif style:
            item.number_format = style
        return item

    def heading(sheet, *names: str) -> None:
        sheet.append([cell(sheet, name, "bold") for name in names])

    sheet = add_sheet("Summary", [24, 18])
    heading(sheet, "Sales overview", "")
    sheet.append(["From", cell(sheet, date.fromisoformat(summary["first_date"]), "yyyy-mm-dd")])
    sheet.append(["To", cell(sheet, date.fromisoformat(summary["last_date"]), "yyyy-mm-dd")])
    sheet.append(["Revenue", cell(sheet, summary["revenue"], money_format)])
    sheet.append(["Orders", summary["orders"]])
    sheet.append(["Average order", cell(sheet, summary["average_order"], money_format)])
    for title, points, name in (
        ("Month", summary["months"], month_name),
        ("Category", summary["categories"], str),
    ):
        sheet.append([])
        heading(sheet, title, "Revenue")
        for point in points:
            sheet.append([cell(sheet, name(point["label"])), cell(sheet, point["revenue"], money_format)])

    sheet = add_sheet("Valid sales", [14, 18, 24, 16])
    heading(sheet, "Date", "Order ID", "Category", "Amount")
    for sale in sales:
        sheet.append([
            cell(sheet, sale.date, "yyyy-mm-dd"),
            cell(sheet, sale.order_id),
            cell(sheet, sale.category),
            cell(sheet, sale.amount, money_format),
        ])

    sheet = add_sheet("Problems", [8, 20, 28, 18])
    heading(sheet, "Row", "Column", "Value", "Problem")
    for problem in problems:
        sheet.append([
            problem.row,
            cell(sheet, problem.column),
            cell(sheet, problem.value),
            PROBLEM_NAMES[problem.type],
        ])

    output = io.BytesIO()
    workbook.save(output)
    return output.getvalue()


def build_pdf(summary: Summary, invalid_rows: int, currency: str) -> bytes:
    pdf = FPDF()
    pdf.core_fonts_encoding = "cp1252"
    pdf.set_title("Sales overview")
    pdf.set_margin(18)
    pdf.add_page()

    def text(value: str) -> str:
        # The built-in PDF fonts only have Western European letters.
        return value.encode("cp1252", "replace").decode("cp1252")

    pdf.set_font("Helvetica", "B", 20)
    pdf.cell(0, 10, "Sales overview", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", size=10)
    pdf.set_text_color(100)
    note = f"{summary['first_date']} to {summary['last_date']}"
    if invalid_rows:
        note += f"  |  {invalid_rows:,} rows with problems left out"
    pdf.cell(0, 6, note, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(6)

    cards = (
        ("Revenue", format_money(summary["revenue"], currency)),
        ("Orders", f"{summary['orders']:,}"),
        ("Average order", format_money(summary["average_order"], currency)),
    )
    width = pdf.epw / 3
    for name, _ in cards:
        pdf.cell(width, 6, name)
    pdf.ln()
    pdf.set_text_color(20)
    pdf.set_font("Helvetica", "B", 15)
    for _, value in cards:
        pdf.cell(width, 9, text(value))
    pdf.ln(16)

    def bars(title: str, points: list[Point], name) -> None:
        if pdf.will_page_break(24):
            pdf.add_page()
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 9, title, new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", size=10)
        largest = max((p["revenue"] for p in points), default=0)
        for point in points:
            if pdf.will_page_break(7):
                pdf.add_page()
            label = text(name(point["label"]))
            while pdf.get_string_width(label) > 42:
                label = label[:-4] + "..."
            pdf.cell(46, 7, label)
            size = 85 * point["revenue"] / largest if largest > 0 else 0
            if size > 0:
                pdf.set_fill_color(29, 158, 117)
                pdf.rect(pdf.get_x(), pdf.get_y() + 1.5, size, 4, "F")
            pdf.cell(0, 7, text(format_money(point["revenue"], currency)), align="R", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(5)

    months = "Revenue by month" + (f" (last {len(summary['months'])})" if summary["months_hidden"] else "")
    bars(months, summary["months"], month_name)
    bars("Revenue by category", summary["categories"], str)
    return bytes(pdf.output())

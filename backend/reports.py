"""Builds the Excel and PDF reports."""

import io
from dataclasses import dataclass
from datetime import date

from fpdf import FPDF
from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell
from openpyxl.styles import Font

from .summary import Point, Summary
from .validation import Problem, Sale

SYMBOLS = {"USD": "$", "BRL": "R$", "EUR": "€"}


@dataclass(frozen=True)
class Texts:
    """Everything in a report that changes with the language."""

    file_name: str
    title: str
    period: str
    left_out: str
    revenue: str
    orders: str
    average_order: str
    start: str
    end: str
    month: str
    category: str
    by_month: str
    last_months: str
    by_category: str
    others: str
    valid_sales: str
    sale_columns: tuple[str, ...]
    problems: str
    problem_columns: tuple[str, ...]
    problem_names: dict[str, str]
    months: tuple[str, ...]
    date_format: str
    excel_date: str
    decimal_comma: bool

    def number(self, value: float, places: int = 0) -> str:
        text = f"{value:,.{places}f}"
        return text.translate(str.maketrans(",.", ".,")) if self.decimal_comma else text

    def money(self, value: float, currency: str) -> str:
        space = " " if self.decimal_comma else ""
        return f"{'-' if value < 0 else ''}{SYMBOLS[currency]}{space}{self.number(abs(value), 2)}"

    def day(self, iso: str) -> str:
        return date.fromisoformat(iso).strftime(self.date_format)

    def month_name(self, label: str) -> str:
        year, month = label.split("-")
        return f"{self.months[int(month) - 1]} {year}"


TEXTS = {
    "en": Texts(
        file_name="sales-report",
        title="Sales overview",
        period="{} to {}",
        left_out="{} rows with problems left out",
        revenue="Revenue",
        orders="Orders",
        average_order="Average order",
        start="From",
        end="To",
        month="Month",
        category="Category",
        by_month="Revenue by month",
        last_months="Revenue by month (last {})",
        by_category="Revenue by category",
        others="{} more",
        valid_sales="Valid sales",
        sale_columns=("Date", "Order ID", "Category", "Amount"),
        problems="Problems",
        problem_columns=("Row", "Column", "Value", "Problem"),
        problem_names={
            "invalid_date": "Invalid date",
            "invalid_amount": "Invalid amount",
            "missing_value": "Missing value",
            "duplicate": "Duplicate",
        },
        months=("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"),
        date_format="%Y-%m-%d",
        excel_date="yyyy-mm-dd",
        decimal_comma=False,
    ),
    "pt": Texts(
        file_name="relatorio-de-vendas",
        title="Resumo das vendas",
        period="{} a {}",
        left_out="{} linhas com problemas ficaram de fora",
        revenue="Faturamento",
        orders="Pedidos",
        average_order="Valor médio",
        start="De",
        end="Até",
        month="Mês",
        category="Categoria",
        by_month="Faturamento por mês",
        last_months="Faturamento por mês (últimos {})",
        by_category="Faturamento por categoria",
        others="Outras {}",
        valid_sales="Vendas válidas",
        sale_columns=("Data", "Pedido", "Categoria", "Valor"),
        problems="Problemas",
        problem_columns=("Linha", "Coluna", "Valor", "Problema"),
        problem_names={
            "invalid_date": "Data inválida",
            "invalid_amount": "Valor inválido",
            "missing_value": "Campo vazio",
            "duplicate": "Pedido repetido",
        },
        months=("jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"),
        date_format="%d/%m/%Y",
        excel_date="dd/mm/yyyy",
        decimal_comma=True,
    ),
}


def _categories(summary: Summary, texts: Texts) -> list[Point]:
    if not summary["other_categories"]:
        return summary["categories"]
    others = texts.others.format(summary["other_categories"])
    return [*summary["categories"], {"label": others, "revenue": summary["other_revenue"]}]


def build_xlsx(
    summary: Summary, sales: list[Sale], problems: list[Problem], currency: str, texts: Texts
) -> bytes:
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

    sheet = add_sheet(texts.title, [24, 18])
    heading(sheet, texts.title, "")
    sheet.append([texts.start, cell(sheet, date.fromisoformat(summary["first_date"]), texts.excel_date)])
    sheet.append([texts.end, cell(sheet, date.fromisoformat(summary["last_date"]), texts.excel_date)])
    sheet.append([texts.revenue, cell(sheet, summary["revenue"], money_format)])
    sheet.append([texts.orders, summary["orders"]])
    sheet.append([texts.average_order, cell(sheet, summary["average_order"], money_format)])
    for title, points, name in (
        (texts.month, summary["months"], texts.month_name),
        (texts.category, _categories(summary, texts), str),
    ):
        sheet.append([])
        heading(sheet, title, texts.revenue)
        for point in points:
            sheet.append([cell(sheet, name(point["label"])), cell(sheet, point["revenue"], money_format)])

    sheet = add_sheet(texts.valid_sales, [14, 18, 24, 16])
    heading(sheet, *texts.sale_columns)
    for sale in sales:
        sheet.append([
            cell(sheet, sale.date, texts.excel_date),
            cell(sheet, sale.order_id),
            cell(sheet, sale.category),
            cell(sheet, sale.amount, money_format),
        ])

    sheet = add_sheet(texts.problems, [8, 20, 28, 18])
    heading(sheet, *texts.problem_columns)
    for problem in problems:
        sheet.append([
            problem.row,
            cell(sheet, problem.column),
            cell(sheet, problem.value),
            texts.problem_names[problem.type],
        ])

    output = io.BytesIO()
    workbook.save(output)
    return output.getvalue()


def build_pdf(summary: Summary, invalid_rows: int, currency: str, texts: Texts) -> bytes:
    pdf = FPDF()
    pdf.core_fonts_encoding = "cp1252"
    pdf.set_title(texts.title)
    pdf.set_margin(18)
    pdf.add_page()

    def text(value: str) -> str:
        # The built-in PDF fonts only have Western European letters.
        return value.encode("cp1252", "replace").decode("cp1252")

    pdf.set_font("Helvetica", "B", 20)
    pdf.cell(0, 10, texts.title, new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", size=10)
    pdf.set_text_color(100)
    note = texts.period.format(texts.day(summary["first_date"]), texts.day(summary["last_date"]))
    if invalid_rows:
        note += "  |  " + texts.left_out.format(texts.number(invalid_rows))
    pdf.cell(0, 6, note, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(6)

    cards = (
        (texts.revenue, texts.money(summary["revenue"], currency)),
        (texts.orders, texts.number(summary["orders"])),
        (texts.average_order, texts.money(summary["average_order"], currency)),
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
            pdf.cell(0, 7, text(texts.money(point["revenue"], currency)), align="R", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(5)

    months = summary["months"]
    title = texts.last_months.format(len(months)) if summary["months_hidden"] else texts.by_month
    bars(title, months, texts.month_name)
    bars(texts.by_category, _categories(summary, texts), str)
    return bytes(pdf.output())

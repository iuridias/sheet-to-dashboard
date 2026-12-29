"""Creates the fictional spreadsheets used by the "Try with sample data" button."""

import random
from datetime import date, timedelta
from pathlib import Path

from openpyxl import Workbook

random.seed(2026)
CATEGORIES = {"Apparel": (40, 45), "Shoes": (75, 25), "Accessories": (18, 22), "Home": (55, 8)}

rows = []
for i in range(512):
    # The exponent below 1 puts more sales in the last months.
    day = date(2026, 1, 1) + timedelta(days=int(181 * random.random() ** 0.7))
    category = random.choices(list(CATEGORIES), [weight for _, weight in CATEGORIES.values()])[0]
    amount = round(CATEGORIES[category][0] * random.uniform(0.7, 2.4), 2)
    rows.append([day.strftime("%d/%m/%Y"), "", category, amount])
rows.sort(key=lambda row: row[0].split("/")[::-1])
for i, row in enumerate(rows):
    row[1] = f"A-{1001 + i}"

for index in (35, 120, 260, 341, 480):
    rows[index][0] = random.choice(["31/02/2026", "2026-13-05", "?"])
for index in (82, 199, 305, 450):
    rows[index][3] = None
for index in (207, 330, 402):
    rows[index][1] = rows[index - 9][1]

PORTUGUESE = {"Apparel": "Roupas", "Shoes": "Calçados", "Accessories": "Acessórios", "Home": "Casa"}
PUBLIC = Path(__file__).parent.parent / "frontend/public"


def save(name: str, title: str, header: list[str], translate: dict[str, str]) -> None:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = title
    sheet.append(header)
    for day, order, category, amount in rows:
        sheet.append([day, order, translate.get(category, category), amount])
    for letter in "ABCD":
        sheet.column_dimensions[letter].width = 16
    workbook.save(PUBLIC / name)


save("sample-sales.xlsx", "Sales", ["Date", "Order ID", "Category", "Amount"], {})
save("vendas-exemplo.xlsx", "Vendas", ["Data", "Pedido", "Categoria", "Valor"], PORTUGUESE)

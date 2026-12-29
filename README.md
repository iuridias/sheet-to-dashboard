# Sheet to Dashboard

Upload a sales spreadsheet, see which rows have problems and get a dashboard with Excel and PDF reports.

**[Open the live demo](https://sheet-to-dashboard.vercel.app)** and click "Try with sample data".

![Dashboard with revenue, orders, average order and two charts](docs/dashboard.jpg)

> **This is a demo project.** Its purpose is to show this tech stack working together, from reading files to the final report. It is not a commercial product, and the sample data is fictional.

## Features

- Reads `.csv` and `.xlsx` files, with up to 4 MB and 50,000 rows
- Finds the date, order, category and amount columns, or lets you choose them
- Points out invalid dates, invalid amounts, missing values and repeated orders, with the row number
- Understands day-first and month-first dates, and amounts like `1,234.50` and `1.234,50`
- Shows revenue, orders, average order, and revenue by month and by category
- Exports an Excel file (summary, valid sales and problems) and a PDF
- Works in English and Portuguese: it follows the browser language, and you can switch at any time
- Keeps nothing: files are read in memory and never stored

## Tech stack

- **Back end:** Python, FastAPI, pandas, openpyxl, fpdf2
- **Front end:** React, TypeScript, Vite
- **Tests:** pytest

## Running locally

You need Python 3.11+ and Node.js 22+.

```bash
python -m venv .venv
.venv/Scripts/activate        # Windows
# source .venv/bin/activate   # macOS and Linux
pip install -r requirements-dev.txt
uvicorn backend.main:app --port 8010
```

In another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5190 and click **Try with sample data**. The API documentation is at http://127.0.0.1:8010/api/docs.

To run the tests:

```bash
pytest
```

## How it works

| File | What it does |
|---|---|
| `backend/reader.py` | Turns a CSV or Excel file into numbered rows |
| `backend/validation.py` | Finds the columns and checks every row |
| `backend/summary.py` | Calculates the dashboard numbers |
| `backend/reports.py` | Builds the Excel and PDF reports |
| `backend/main.py` | HTTP API |
| `frontend/src/i18n.ts` | English and Portuguese texts |
| `frontend/src` | Upload, column matching, review and dashboard screens |

Some decisions:

- **Dates and decimals are decided by the whole column.** `03/04/2026` alone is ambiguous, but `31/03/2026` in the same column shows that the day comes first. If nothing settles it, the day comes first and the person can change it.
- **Repeated orders keep the first valid row.** The others are listed as problems.
- **Amounts are added as decimals, not floats,** so cents always match.
- **Text from the file never becomes a formula** in the exported Excel file.

## Limits

- Only the first sheet of an Excel file is read.
- The PDF shows Western European characters only. Others appear as `?`.

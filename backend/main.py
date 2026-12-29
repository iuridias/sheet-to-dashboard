"""HTTP API. Files are read in memory and never stored."""

import json
from collections import Counter
from dataclasses import asdict
from typing import Annotated, Literal

from fastapi import FastAPI, File, Form, HTTPException, Response, UploadFile

from .reader import MAX_FILE_BYTES, FileError, read_table
from .reports import build_pdf, build_xlsx
from .summary import summarize
from .validation import FIELDS, DateOrder, Mapping, Result, guess_mapping, validate

MAX_PROBLEMS_SHOWN = 200

app = FastAPI(title="Sheet to Dashboard API", docs_url="/api/docs", openapi_url="/api/openapi.json")

Upload = Annotated[UploadFile, File()]
MappingText = Annotated[str | None, Form()]
DateOrderChoice = Annotated[DateOrder | None, Form()]


def _open(file: UploadFile):
    try:
        # One extra byte is enough to know that the limit was passed.
        return read_table(file.filename or "", file.file.read(MAX_FILE_BYTES + 1))
    except FileError as error:
        raise HTTPException(422, str(error)) from error


def _parse_mapping(text: str, columns: int) -> Mapping:
    try:
        mapping = json.loads(text)
    except ValueError:
        mapping = None
    valid = (
        isinstance(mapping, dict)
        and set(mapping) == set(FIELDS)
        and all(type(i) is int and 0 <= i < columns for i in mapping.values())
        and len(set(mapping.values())) == len(FIELDS)
    )
    if not valid:
        raise HTTPException(422, "Choose a different column for each field.")
    return mapping


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/analyze")
def analyze(file: Upload, mapping: MappingText = None, date_order: DateOrderChoice = None) -> dict:
    header, rows = _open(file)
    chosen = _parse_mapping(mapping, len(header)) if mapping else guess_mapping(header)
    answer = {"columns": header, "mapping": chosen, "total_rows": len(rows)}
    if len(chosen) < len(FIELDS):
        return {**answer, "status": "needs_mapping"}

    result: Result = validate(header, rows, chosen, date_order)
    return {
        **answer,
        "status": "ready",
        "date_order": result.date_order,
        "valid_rows": len(result.sales),
        "problem_counts": Counter(p.type for p in result.problems),
        "problems": [asdict(p) for p in result.problems[:MAX_PROBLEMS_SHOWN]],
        "summary": summarize(result.sales),
    }


@app.post("/api/report")
def report(
    file: Upload,
    mapping: Annotated[str, Form()],
    format: Annotated[Literal["xlsx", "pdf"], Form()],
    date_order: DateOrderChoice = None,
    currency: Annotated[Literal["USD", "BRL", "EUR"], Form()] = "USD",
) -> Response:
    header, rows = _open(file)
    result = validate(header, rows, _parse_mapping(mapping, len(header)), date_order)
    summary = summarize(result.sales)
    if summary is None:
        raise HTTPException(422, "There are no valid rows to report.")
    if format == "pdf":
        content = build_pdf(summary, len(rows) - len(result.sales), currency)
        media_type = "application/pdf"
    else:
        content = build_xlsx(summary, result.sales, result.problems, currency)
        media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    return Response(
        content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="sales-report.{format}"'},
    )

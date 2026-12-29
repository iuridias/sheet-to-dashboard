import { TEXTS, type ErrorCode, type Language } from "./i18n";

export const FIELDS = ["date", "order_id", "category", "amount"] as const;
export type Field = (typeof FIELDS)[number];
export type Mapping = Partial<Record<Field, number>>;
export type DateOrder = "dmy" | "mdy";
export type Currency = "USD" | "BRL" | "EUR";
export type ProblemType = "invalid_date" | "invalid_amount" | "missing_value" | "duplicate";

export interface Point {
  label: string;
  revenue: number;
}

export interface Summary {
  revenue: number;
  orders: number;
  average_order: number;
  first_date: string;
  last_date: string;
  months: Point[];
  months_hidden: number;
  categories: Point[];
  other_categories: number;
  other_revenue: number;
}

interface Base {
  columns: string[];
  mapping: Mapping;
  total_rows: number;
}

export interface NeedsMapping extends Base {
  status: "needs_mapping";
}

export interface Ready extends Base {
  status: "ready";
  date_order: DateOrder;
  valid_rows: number;
  problem_counts: Partial<Record<ProblemType, number>>;
  problems: { row: number; column: string; value: string; type: ProblemType }[];
  summary: Summary | null;
}

export type Analysis = NeedsMapping | Ready;

/** An error that the screens show in the current language. */
export class AppError extends Error {
  constructor(readonly code: ErrorCode) {
    super(code);
  }
}

export const errorCode = (error: unknown): ErrorCode => (error instanceof AppError ? error.code : "unknown");

const MAX_BYTES = 4 * 1024 * 1024;

async function post(path: string, file: File, fields: Record<string, string | undefined>): Promise<Response> {
  if (file.size > MAX_BYTES) throw new AppError("file_too_large");
  const body = new FormData();
  body.append("file", file);
  for (const [name, value] of Object.entries(fields)) if (value) body.append(name, value);

  let response: Response;
  try {
    response = await fetch(path, { method: "POST", body });
  } catch {
    throw new AppError("offline");
  }
  if (!response.ok) {
    const code = await response.json().then((data) => data.detail?.code, () => null);
    throw new AppError(typeof code === "string" && code in TEXTS.en.errors ? (code as ErrorCode) : "unknown");
  }
  return response;
}

export async function analyze(file: File, mapping?: Mapping, dateOrder?: DateOrder): Promise<Analysis> {
  const response = await post("/api/analyze", file, {
    mapping: mapping && JSON.stringify(mapping),
    date_order: dateOrder,
  });
  return response.json();
}

export async function downloadReport(
  file: File,
  analysis: Ready,
  format: "xlsx" | "pdf",
  currency: Currency,
  language: Language,
) {
  const response = await post("/api/report", file, {
    mapping: JSON.stringify(analysis.mapping),
    date_order: analysis.date_order,
    format,
    currency,
    language,
  });
  const url = URL.createObjectURL(await response.blob());
  const link = document.createElement("a");
  link.href = url;
  link.download = `${TEXTS[language].report}.${format}`;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 10_000);
}

export async function fetchSample(name: string): Promise<File> {
  const response = await fetch(`/${name}`).catch(() => null);
  if (!response?.ok) throw new AppError("sample");
  return new File([await response.blob()], name);
}

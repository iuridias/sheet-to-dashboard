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

const MAX_BYTES = 4 * 1024 * 1024;

async function post(path: string, file: File, fields: Record<string, string | undefined>): Promise<Response> {
  if (file.size > MAX_BYTES) throw new Error("The file is larger than 4 MB.");
  const body = new FormData();
  body.append("file", file);
  for (const [name, value] of Object.entries(fields)) if (value) body.append(name, value);

  let response: Response;
  try {
    response = await fetch(path, { method: "POST", body });
  } catch {
    throw new Error("Could not reach the server. Check your connection and try again.");
  }
  if (!response.ok) {
    const detail = await response.json().then((data) => data.detail, () => null);
    throw new Error(typeof detail === "string" ? detail : "Something went wrong. Try again.");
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

export async function downloadReport(file: File, analysis: Ready, format: "xlsx" | "pdf", currency: Currency) {
  const response = await post("/api/report", file, {
    mapping: JSON.stringify(analysis.mapping),
    date_order: analysis.date_order,
    format,
    currency,
  });
  const url = URL.createObjectURL(await response.blob());
  const link = document.createElement("a");
  link.href = url;
  link.download = `sales-report.${format}`;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 10_000);
}

export async function fetchSample(): Promise<File> {
  const response = await fetch("/sample-sales.xlsx").catch(() => null);
  if (!response?.ok) throw new Error("Could not load the sample. Try again.");
  return new File([await response.blob()], "sample-sales.xlsx");
}

import { useState } from "react";
import { downloadReport, type Currency, type Point, type Ready, type Summary } from "./api";

interface Props {
  file: File;
  analysis: Ready;
  summary: Summary;
  onBack: () => void;
}

// Dates are fixed to UTC so that no time zone moves them to the day before.
const day = (iso: string) =>
  new Date(`${iso}T00:00:00Z`).toLocaleDateString("en-US", { dateStyle: "medium", timeZone: "UTC" });
const month = (label: string, year: "2-digit" | "numeric") =>
  new Date(`${label}-01T00:00:00Z`).toLocaleDateString("en-US", { month: "short", year, timeZone: "UTC" });

export function Dashboard({ file, analysis, summary, onBack }: Props) {
  const [currency, setCurrency] = useState<Currency>("USD");
  const [downloading, setDownloading] = useState<"xlsx" | "pdf" | null>(null);
  const [error, setError] = useState("");
  const money = (value: number, compact = false) =>
    value.toLocaleString("en-US", {
      style: "currency",
      currency,
      ...(compact && { notation: "compact", maximumFractionDigits: 1 }),
    });
  const invalidRows = analysis.total_rows - analysis.valid_rows;

  async function download(format: "xlsx" | "pdf") {
    setDownloading(format);
    setError("");
    try {
      await downloadReport(file, analysis, format, currency);
    } catch (problem) {
      setError(problem instanceof Error ? problem.message : "Something went wrong. Try again.");
    } finally {
      setDownloading(null);
    }
  }

  return (
    <section>
      <div className="heading">
        <div>
          <h1 tabIndex={-1}>Sales overview</h1>
          <p className="muted">
            {day(summary.first_date)} to {day(summary.last_date)}
            {invalidRows > 0 && <> · <button className="link" onClick={onBack}>{invalidRows.toLocaleString("en-US")} rows left out</button></>}
          </p>
        </div>
        <div className="actions">
          <label className="inline">
            Currency{" "}
            <select value={currency} onChange={(event) => setCurrency(event.target.value as Currency)}>
              <option>USD</option><option>BRL</option><option>EUR</option>
            </select>
          </label>
          <button disabled={downloading !== null} onClick={() => download("xlsx")}>{downloading === "xlsx" ? "Preparing…" : "Download Excel"}</button>
          <button disabled={downloading !== null} onClick={() => download("pdf")}>{downloading === "pdf" ? "Preparing…" : "Download PDF"}</button>
        </div>
      </div>
      <p className="error" role="alert">{error}</p>

      <dl className="metrics">
        <div><dt>Revenue</dt><dd>{money(summary.revenue)}</dd></div>
        <div><dt>Orders</dt><dd>{summary.orders.toLocaleString("en-US")}</dd></div>
        <div><dt>Average order</dt><dd>{money(summary.average_order)}</dd></div>
      </dl>

      <div className="charts">
        <div className="card">
          <h2>Revenue by month</h2>
          {summary.months_hidden > 0 && <p className="muted">Last {summary.months.length} months</p>}
          <Columns points={summary.months} money={money} />
        </div>
        <div className="card">
          <h2>Revenue by category</h2>
          <Bars points={summary.categories} money={money} />
        </div>
      </div>
    </section>
  );
}

type Money = (value: number, compact?: boolean) => string;

const share = (value: number, points: Point[]) => {
  const largest = Math.max(...points.map((point) => point.revenue));
  return largest > 0 ? `${Math.max(0, (value / largest) * 100)}%` : "0%";
};

function Columns({ points, money }: { points: Point[]; money: Money }) {
  return (
    <div className="scroll" tabIndex={0} role="region" aria-label="Revenue by month">
      <ol className="columns">
        {points.map((point) => (
          <li key={point.label} title={`${month(point.label, "numeric")}: ${money(point.revenue)}`}>
            <span className="track">
              <span className="value">{money(point.revenue, true)}</span>
              <span className="fill" style={{ height: `calc((100% - 1.5rem) * ${parseFloat(share(point.revenue, points)) / 100})` }} />
            </span>
            <span className="muted">{month(point.label, points.length > 12 ? "2-digit" : "numeric")}</span>
          </li>
        ))}
      </ol>
    </div>
  );
}

function Bars({ points, money }: { points: Point[]; money: Money }) {
  return (
    <ul className="bars">
      {points.map((point, index) => (
        <li key={index}>
          <span>{point.label}</span>
          <span>{money(point.revenue)}</span>
          <span className="fill" style={{ width: share(point.revenue, points) }} />
        </li>
      ))}
    </ul>
  );
}

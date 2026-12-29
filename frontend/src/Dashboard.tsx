import { useState } from "react";
import { downloadReport, errorCode, type Currency, type Point, type Ready, type Summary } from "./api";
import { useTexts, type ErrorCode, type Language } from "./i18n";

interface Props {
  file: File;
  analysis: Ready;
  summary: Summary;
  language: Language;
  onBack: () => void;
}

// Dates are fixed to UTC so that no time zone moves them to the day before.
const day = (iso: string, locale: string) =>
  new Date(`${iso}T00:00:00Z`).toLocaleDateString(locale, { dateStyle: "medium", timeZone: "UTC" });
const month = (label: string, locale: string) => {
  const name = new Date(`${label}-01T00:00:00Z`).toLocaleDateString(locale, { month: "short", timeZone: "UTC" });
  return `${name.replace(".", "")} ${label.slice(0, 4)}`;
};

export function Dashboard({ file, analysis, summary, language, onBack }: Props) {
  const t = useTexts();
  const [currency, setCurrency] = useState<Currency>(language === "pt" ? "BRL" : "USD");
  const [downloading, setDownloading] = useState<"xlsx" | "pdf" | null>(null);
  const [error, setError] = useState<ErrorCode | null>(null);
  const money = (value: number, compact = false) =>
    value.toLocaleString(t.locale, {
      style: "currency",
      currency,
      ...(compact && { notation: "compact", maximumFractionDigits: 1 }),
    });
  const count = (value: number) => value.toLocaleString(t.locale);
  const invalidRows = analysis.total_rows - analysis.valid_rows;

  const categories = summary.other_categories
    ? [...summary.categories, { label: t.others(count(summary.other_categories)), revenue: summary.other_revenue }]
    : summary.categories;

  async function download(format: "xlsx" | "pdf") {
    setDownloading(format);
    setError(null);
    try {
      await downloadReport(file, analysis, format, currency, language);
    } catch (problem) {
      setError(errorCode(problem));
    } finally {
      setDownloading(null);
    }
  }

  return (
    <section>
      <div className="heading">
        <div>
          <h1 tabIndex={-1}>{t.overview}</h1>
          <p className="muted">
            {t.period(day(summary.first_date, t.locale), day(summary.last_date, t.locale))}
            {invalidRows > 0 && <> · <button className="link" onClick={onBack}>{t.leftOut(count(invalidRows))}</button></>}
          </p>
        </div>
        <div className="actions">
          <label className="inline">
            {t.currency}{" "}
            <select value={currency} onChange={(event) => setCurrency(event.target.value as Currency)}>
              <option>USD</option><option>BRL</option><option>EUR</option>
            </select>
          </label>
          <button disabled={downloading !== null} onClick={() => download("xlsx")}>{downloading === "xlsx" ? t.preparing : t.excel}</button>
          <button disabled={downloading !== null} onClick={() => download("pdf")}>{downloading === "pdf" ? t.preparing : t.pdf}</button>
        </div>
      </div>
      <p className="error" role="alert">{error && t.errors[error]}</p>

      <dl className="metrics">
        <div><dt>{t.revenue}</dt><dd>{money(summary.revenue)}</dd></div>
        <div><dt>{t.orders}</dt><dd>{count(summary.orders)}</dd></div>
        <div><dt>{t.averageOrder}</dt><dd>{money(summary.average_order)}</dd></div>
      </dl>

      <div className="charts">
        <div className="card">
          <h2>{t.byMonth}</h2>
          {summary.months_hidden > 0 && <p className="muted">{t.lastMonths(count(summary.months.length))}</p>}
          <Columns points={summary.months} money={money} />
        </div>
        <div className="card">
          <h2>{t.byCategory}</h2>
          <Bars points={categories} money={money} />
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
  const t = useTexts();
  return (
    <div className="scroll" tabIndex={0} role="region" aria-label={t.byMonth}>
      <ol className="columns">
        {points.map((point) => (
          <li key={point.label} title={`${month(point.label, t.locale)}: ${money(point.revenue)}`}>
            <span className="track">
              <span className="value">{money(point.revenue, true)}</span>
              <span className="fill" style={{ height: `calc((100% - 1.5rem) * ${parseFloat(share(point.revenue, points)) / 100})` }} />
            </span>
            <span className="muted">{month(point.label, t.locale)}</span>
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

import { useState, type FormEvent } from "react";
import { FIELDS, type Analysis, type Field, type Mapping } from "./api";

const LABELS: Record<Field, string> = { date: "Date", order_id: "Order ID", category: "Category", amount: "Amount" };

interface Props {
  analysis: Analysis;
  busy: boolean;
  onSubmit: (mapping: Mapping) => void;
}

export function MappingStep({ analysis, busy, onSubmit }: Props) {
  const [mapping, setMapping] = useState<Mapping>(analysis.mapping);
  const [error, setError] = useState("");

  function submit(event: FormEvent) {
    event.preventDefault();
    const chosen = FIELDS.map((field) => mapping[field]);
    if (chosen.includes(undefined)) return setError("Choose a column for every field.");
    if (new Set(chosen).size < FIELDS.length) return setError("Choose a different column for each field.");
    onSubmit(mapping);
  }

  return (
    <section>
      <h1 tabIndex={-1}>Match your columns</h1>
      <p className="muted">Tell us which column has each piece of information.</p>
      <form className="card" onSubmit={submit}>
        {FIELDS.map((field) => (
          <label key={field} className="field">
            {LABELS[field]}
            <select
              value={mapping[field] ?? ""}
              onChange={(event) => {
                const { value } = event.target;
                setError("");
                setMapping({ ...mapping, [field]: value === "" ? undefined : Number(value) });
              }}
            >
              <option value="">Choose a column</option>
              {analysis.columns.map((name, index) => <option key={index} value={index}>{name}</option>)}
            </select>
          </label>
        ))}
        <p className="error" role="alert">{error}</p>
        <button className="primary" disabled={busy}>{busy ? "Checking…" : "Check rows"}</button>
      </form>
    </section>
  );
}

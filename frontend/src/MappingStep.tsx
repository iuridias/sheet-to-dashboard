import { useState, type FormEvent } from "react";
import { FIELDS, type Analysis, type Mapping } from "./api";
import { useTexts } from "./i18n";

interface Props {
  analysis: Analysis;
  busy: boolean;
  onSubmit: (mapping: Mapping) => void;
}

export function MappingStep({ analysis, busy, onSubmit }: Props) {
  const t = useTexts();
  const [mapping, setMapping] = useState<Mapping>(analysis.mapping);
  const [error, setError] = useState<"missing" | "repeated" | null>(null);

  function submit(event: FormEvent) {
    event.preventDefault();
    const chosen = FIELDS.map((field) => mapping[field]);
    if (chosen.includes(undefined)) return setError("missing");
    if (new Set(chosen).size < FIELDS.length) return setError("repeated");
    onSubmit(mapping);
  }

  return (
    <section>
      <h1 tabIndex={-1}>{t.matchTitle}</h1>
      <p className="muted">{t.matchNote}</p>
      <form className="card" onSubmit={submit}>
        {FIELDS.map((field) => (
          <label key={field} className="field">
            {t.fields[field]}
            <select
              value={mapping[field] ?? ""}
              onChange={(event) => {
                const { value } = event.target;
                setError(null);
                setMapping({ ...mapping, [field]: value === "" ? undefined : Number(value) });
              }}
            >
              <option value="">{t.chooseColumn}</option>
              {analysis.columns.map((name, index) => <option key={index} value={index}>{name}</option>)}
            </select>
          </label>
        ))}
        <p className="error" role="alert">{error && (error === "missing" ? t.missingColumn : t.errors.bad_mapping)}</p>
        <button className="primary" disabled={busy}>{busy ? t.checking : t.checkRows}</button>
      </form>
    </section>
  );
}

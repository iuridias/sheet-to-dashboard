import { useEffect, useRef, useState } from "react";
import { analyze, errorCode, fetchSample, type Analysis, type DateOrder, type Mapping } from "./api";
import { Dashboard } from "./Dashboard";
import { detectLanguage, saveLanguage, TEXTS, TextsContext, type ErrorCode, type Language } from "./i18n";
import { MappingStep } from "./MappingStep";
import { ReviewStep } from "./ReviewStep";
import { UploadStep } from "./UploadStep";

export function App() {
  const [language, setLanguage] = useState(detectLanguage);
  const t = TEXTS[language];
  useEffect(() => {
    document.documentElement.lang = t.locale;
  }, [t]);

  const [file, setFile] = useState<File | null>(null);
  const [analysis, setAnalysis] = useState<Analysis | null>(null);
  const [reviewed, setReviewed] = useState(false);
  const [choosingColumns, setChoosingColumns] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ErrorCode | null>(null);

  async function run(getFile: () => File | Promise<File>, mapping?: Mapping, dateOrder?: DateOrder) {
    setBusy(true);
    setError(null);
    try {
      const next = await getFile();
      const result = await analyze(next, mapping, dateOrder);
      setFile(next);
      setAnalysis(result);
      setChoosingColumns(false);
      setReviewed(false);
    } catch (problem) {
      setError(errorCode(problem));
    } finally {
      setBusy(false);
    }
  }

  function restart() {
    setFile(null);
    setAnalysis(null);
    setReviewed(false);
    setChoosingColumns(false);
    setError(null);
  }

  const step = !file || !analysis
    ? "upload"
    : analysis.status === "needs_mapping" || choosingColumns
      ? "columns"
      : reviewed ? "dashboard" : "review";

  // Each step replaces the last one, so focus moves to its title.
  const main = useRef<HTMLElement>(null);
  const lastStep = useRef(step);
  useEffect(() => {
    if (lastStep.current === step) return;
    lastStep.current = step;
    main.current?.querySelector("h1")?.focus();
    window.scrollTo(0, 0);
  }, [step]);

  return (
    <TextsContext value={t}>
      <header className="top">
        <span className="brand"><img src="/icon.svg" alt="" width="24" height="24" /> <span>Sheet to Dashboard</span></span>
        <span className="actions">
          <select
            aria-label="Language / Idioma"
            value={language}
            onChange={(event) => {
              const next = event.target.value as Language;
              setLanguage(next);
              saveLanguage(next);
            }}
          >
            <option value="en" lang="en">English</option>
            <option value="pt" lang="pt-BR">Português</option>
          </select>
          {step !== "upload" && <button onClick={restart}>{t.newFile}</button>}
        </span>
      </header>
      <main ref={main} aria-busy={busy}>
        <p className="error" role="alert">{error && t.errors[error]}</p>
        {step === "upload" && (
          <UploadStep busy={busy} onFile={(next) => run(() => next)} onSample={() => run(() => fetchSample(t.sample))} />
        )}
        {step === "columns" && file && analysis && (
          <MappingStep analysis={analysis} busy={busy} onSubmit={(mapping) => run(() => file, mapping)} />
        )}
        {step === "review" && file && analysis?.status === "ready" && (
          <ReviewStep
            fileName={file.name}
            analysis={analysis}
            busy={busy}
            onDateOrder={(order) => run(() => file, analysis.mapping, order)}
            onChangeColumns={() => setChoosingColumns(true)}
            onContinue={() => setReviewed(true)}
          />
        )}
        {step === "dashboard" && file && analysis?.status === "ready" && analysis.summary && (
          <Dashboard
            file={file}
            analysis={analysis}
            summary={analysis.summary}
            language={language}
            onBack={() => setReviewed(false)}
          />
        )}
      </main>
    </TextsContext>
  );
}

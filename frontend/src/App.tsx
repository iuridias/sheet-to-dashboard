import { useEffect, useRef, useState } from "react";
import { analyze, fetchSample, type Analysis, type DateOrder, type Mapping } from "./api";
import { Dashboard } from "./Dashboard";
import { MappingStep } from "./MappingStep";
import { ReviewStep } from "./ReviewStep";
import { UploadStep } from "./UploadStep";

export function App() {
  const [file, setFile] = useState<File | null>(null);
  const [analysis, setAnalysis] = useState<Analysis | null>(null);
  const [reviewed, setReviewed] = useState(false);
  const [choosingColumns, setChoosingColumns] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function run(getFile: () => File | Promise<File>, mapping?: Mapping, dateOrder?: DateOrder) {
    setBusy(true);
    setError("");
    try {
      const next = await getFile();
      const result = await analyze(next, mapping, dateOrder);
      setFile(next);
      setAnalysis(result);
      setChoosingColumns(false);
      setReviewed(false);
    } catch (problem) {
      setError(problem instanceof Error ? problem.message : "Something went wrong. Try again.");
    } finally {
      setBusy(false);
    }
  }

  function restart() {
    setFile(null);
    setAnalysis(null);
    setReviewed(false);
    setChoosingColumns(false);
    setError("");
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
    <>
      <header className="top">
        <span className="brand"><img src="/icon.svg" alt="" width="24" height="24" /> Sheet to Dashboard</span>
        {step !== "upload" && <button onClick={restart}>New file</button>}
      </header>
      <main ref={main} aria-busy={busy}>
        <p className="error" role="alert">{error}</p>
        {step === "upload" && (
          <UploadStep busy={busy} onFile={(next) => run(() => next)} onSample={() => run(fetchSample)} />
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
          <Dashboard file={file} analysis={analysis} summary={analysis.summary} onBack={() => setReviewed(false)} />
        )}
      </main>
    </>
  );
}

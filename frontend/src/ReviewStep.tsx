import type { DateOrder, ProblemType, Ready } from "./api";

const NAMES: Record<ProblemType, string> = {
  invalid_date: "Invalid date",
  invalid_amount: "Invalid amount",
  missing_value: "Missing value",
  duplicate: "Duplicate",
};

interface Props {
  fileName: string;
  analysis: Ready;
  busy: boolean;
  onDateOrder: (order: DateOrder) => void;
  onChangeColumns: () => void;
  onContinue: () => void;
}

export function ReviewStep({ fileName, analysis, busy, onDateOrder, onChangeColumns, onContinue }: Props) {
  const { problems, problem_counts, total_rows, valid_rows } = analysis;
  const invalidRows = total_rows - valid_rows;
  const totalProblems = Object.values(problem_counts).reduce((sum, count) => sum + count, 0);
  const count = (value: number) => value.toLocaleString("en-US");

  return (
    <section>
      <div className="heading">
        <div>
          <h1 tabIndex={-1}>{invalidRows ? "Review the problems" : "Everything looks good"}</h1>
          <p className="muted">
            {fileName}: {count(total_rows)} rows read, {count(valid_rows)} valid, {count(invalidRows)} with problems
          </p>
        </div>
        {valid_rows > 0 && (
          <button className="primary" disabled={busy} onClick={onContinue}>
            {invalidRows ? "Continue with valid rows" : "See dashboard"}
          </button>
        )}
      </div>

      <div className="options">
        <label>
          Dates like 03/04 mean{" "}
          <select value={analysis.date_order} disabled={busy} onChange={(e) => onDateOrder(e.target.value as DateOrder)}>
            <option value="dmy">3 April (day first)</option>
            <option value="mdy">March 4 (month first)</option>
          </select>
        </label>
        <button disabled={busy} onClick={onChangeColumns}>Change columns</button>
      </div>

      {valid_rows === 0 && (
        <p className="card">No row can be used yet. Check the columns above, or fix the file and send it again.</p>
      )}

      {totalProblems > 0 && (
        <>
          <ul className="counts" aria-label="Problems by type">
            {(Object.keys(NAMES) as ProblemType[]).filter((type) => problem_counts[type]).map((type) => (
              <li key={type}><strong>{count(problem_counts[type]!)}</strong> {NAMES[type].toLowerCase()}</li>
            ))}
          </ul>
          <div className="card table" tabIndex={0} role="region" aria-label="Problems found">
            <table>
              <thead>
                <tr><th>Row</th><th>Column</th><th>Value</th><th>Problem</th></tr>
              </thead>
              <tbody>
                {problems.map((problem, index) => (
                  <tr key={index}>
                    <td>{problem.row}</td>
                    <td>{problem.column}</td>
                    <td>{problem.value || <span className="muted">(empty)</span>}</td>
                    <td><span className="badge">{NAMES[problem.type]}</span></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {totalProblems > problems.length && (
            <p className="muted">Showing the first {problems.length} of {count(totalProblems)}. The Excel report has all of them.</p>
          )}
        </>
      )}
    </section>
  );
}

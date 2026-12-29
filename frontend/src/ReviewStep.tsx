import type { DateOrder, ProblemType, Ready } from "./api";
import { useTexts } from "./i18n";

interface Props {
  fileName: string;
  analysis: Ready;
  busy: boolean;
  onDateOrder: (order: DateOrder) => void;
  onChangeColumns: () => void;
  onContinue: () => void;
}

export function ReviewStep({ fileName, analysis, busy, onDateOrder, onChangeColumns, onContinue }: Props) {
  const t = useTexts();
  const { problems, problem_counts, total_rows, valid_rows } = analysis;
  const invalidRows = total_rows - valid_rows;
  const totalProblems = Object.values(problem_counts).reduce((sum, count) => sum + count, 0);
  const count = (value: number) => value.toLocaleString(t.locale);

  return (
    <section>
      <div className="heading">
        <div>
          <h1 tabIndex={-1}>{invalidRows ? t.reviewTitle : t.allGood}</h1>
          <p className="muted">
            {fileName}: {t.rowsRead(count(total_rows), count(valid_rows), count(invalidRows))}
          </p>
        </div>
        {valid_rows > 0 && (
          <button className="primary" disabled={busy} onClick={onContinue}>
            {invalidRows ? t.continue : t.seeDashboard}
          </button>
        )}
      </div>

      <div className="options">
        <label>
          {t.datesMean}{" "}
          <select value={analysis.date_order} disabled={busy} onChange={(e) => onDateOrder(e.target.value as DateOrder)}>
            <option value="dmy">{t.dayFirst}</option>
            <option value="mdy">{t.monthFirst}</option>
          </select>
        </label>
        <button disabled={busy} onClick={onChangeColumns}>{t.changeColumns}</button>
      </div>

      {valid_rows === 0 && (
        <p className="card">{t.noValidRows}</p>
      )}

      {totalProblems > 0 && (
        <>
          <ul className="counts" aria-label={t.problemsByType}>
            {(Object.keys(t.problems) as ProblemType[]).filter((type) => problem_counts[type]).map((type) => (
              <li key={type}>{t.problems[type]}: <strong>{count(problem_counts[type]!)}</strong></li>
            ))}
          </ul>
          <div className="card table" tabIndex={0} role="region" aria-label={t.problemsFound}>
            <table>
              <thead>
                <tr>{t.headers.map((name) => <th key={name}>{name}</th>)}</tr>
              </thead>
              <tbody>
                {problems.map((problem, index) => (
                  <tr key={index}>
                    <td>{problem.row}</td>
                    <td>{problem.column}</td>
                    <td>{problem.value || <span className="muted">{t.empty}</span>}</td>
                    <td><span className="badge">{t.problems[problem.type]}</span></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {totalProblems > problems.length && (
            <p className="muted">{t.showingFirst(count(problems.length), count(totalProblems))}</p>
          )}
        </>
      )}
    </section>
  );
}

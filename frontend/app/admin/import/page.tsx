"use client";

import Link from "next/link";
import { useRef, useState } from "react";
import { ApiError } from "@/lib/auth";
import { questions, type ImportResult } from "@/lib/questions";

const COLUMNS: [string, string][] = [
  ["type", "MCQ, MSQ or NAT (required)"],
  ["subject", "Subject code (e.g. FARM_MACHINERY) or its exact name (required)"],
  ["topic, subtopic", "Topic and subtopic name or code, from the subject's syllabus"],
  ["difficulty", "easy, moderate or difficult (also medium / hard)"],
  ["kind", "theory or numerical (needs a calculation); leave blank to detect it. NAT is always numerical"],
  ["stem", "Question text; equations as $...$ (required)"],
  ["option_a … option_f", "Options for MCQ/MSQ (up to 8 with option_g, option_h)"],
  ["correct", "Correct letter(s): A, or A,C for MSQ"],
  ["nat_min, nat_max, nat_unit", "NAT answer range; give one value for an exact answer"],
  ["marks", "Marks for the question (default 1)"],
  ["solution", "Worked solution"],
  ["exams", "Examination codes separated by ; (e.g. GATE_AG;ICAR_PG)"],
  ["source", "original, previous_year (or PYQ) or ai_generated (or AI)"],
  ["pyq_exam, pyq_year, pyq_reference", "For previous-year questions"],
  ["question_id", "Optional readable ID such as AG-SWCE-0001; left empty, the next free ID is given"],
];

const JSON_EXAMPLE = `{"questions": [{
  "question_id": "AG-SWCE-0001",
  "exam": ["ICAR_PG", "GATE_AG"],
  "subject": "SWCE", "topic": "Soil and Water Erosion",
  "type": "MCQ", "difficulty": "Easy", "kind": "theory", "marks": 1,
  "question": "Which erosion is caused by raindrop impact?",
  "options": [{"key": "A", "text": "Rill"}, {"key": "B", "text": "Splash"},
              {"key": "C", "text": "Gully"}, {"key": "D", "text": "Stream bank"}],
  "correct_answer": ["B"],
  "explanation": "Raindrop impact detaches soil particles.",
  "source": {"type": "original"}
}]}`;

export default function ImportPage() {
  const fileRef = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [result, setResult] = useState<ImportResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function run(dryRun: boolean) {
    if (!file) return;
    setBusy(true);
    setError(null);
    try {
      setResult(await questions.importFile(file, dryRun));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not read the file.");
      setResult(null);
    } finally {
      setBusy(false);
    }
  }

  const done = result && !result.dry_run && result.created > 0;
  const canImport = result && result.dry_run && result.errors.length === 0 && result.rows > 0;

  return (
    <>
      <h1>Import questions</h1>
      <p className="muted">
        Upload a CSV (UTF-8) or Excel .xlsx file (one question per row) or a JSON file. The file is checked first; questions are
        created only if every row is valid, and always as drafts for review.
      </p>
      <p><a className="button secondary" href="/api/v1/admin/questions-import/template.csv">Download the template (CSV)</a></p>

      <div className="card">
        <div className="actions">
          <input ref={fileRef} type="file" accept=".csv,.xlsx,.json" onChange={(e) => { setFile(e.target.files?.[0] ?? null); setResult(null); setError(null); }} />
          <button className="button" disabled={!file || busy} onClick={() => run(true)}>{busy ? "Checking…" : "Check file"}</button>
        </div>
      </div>

      {error && <p className="error" role="alert">{error}</p>}

      {result && (
        <section>
          <h2>{done ? "Imported" : "Check result"}: {result.file_name}</h2>
          {done ? (
            <div className="notice">
              {result.created} questions created as drafts. <Link href="/admin/questions?status=draft">Review them in the question bank</Link>.
            </div>
          ) : (
            <p>{result.rows} questions found · <b>{result.valid} valid</b> · {result.errors.length} with errors · {result.warnings.length} with warnings</p>
          )}
          {canImport && (
            <p>
              <button className="button" disabled={busy} onClick={() => run(false)}>
                {busy ? "Importing…" : `Import ${result.rows} questions`}
              </button>
            </p>
          )}
          {result.errors.length > 0 && (
            <>
              <h3>Fix these rows, then check again</h3>
              <table className="import-results">
                <thead><tr><th>Row</th><th>Problem</th></tr></thead>
                <tbody>
                  {result.errors.map((e) => <tr key={e.row}><td>{e.row}</td><td className="error">{e.messages.join(" ")}</td></tr>)}
                </tbody>
              </table>
            </>
          )}
          {result.warnings.length > 0 && (
            <details>
              <summary>Warnings ({result.warnings.length} rows) — these do not stop the import</summary>
              <table className="import-results">
                <tbody>
                  {result.warnings.map((w) => <tr key={w.row}><td>{w.row}</td><td>{w.messages.join(" ")}</td></tr>)}
                </tbody>
              </table>
            </details>
          )}
        </section>
      )}

      <h2>Columns</h2>
      <table>
        <tbody>
          {COLUMNS.map(([name, help]) => <tr key={name}><th><code>{name}</code></th><td>{help}</td></tr>)}
        </tbody>
      </table>
      <p className="hint">Subject and topic codes are on the <Link href="/admin/catalog">Catalogue</Link> page. Row numbers match your spreadsheet (the header is row 1).</p>

      <h2>JSON format</h2>
      <p className="muted">
        A list of questions, or <code>{"{\"questions\": [...]}"}</code>. Errors are numbered by question (the first is 1).
        <code> status</code> is ignored: imported questions are always drafts. For a previous-year question use
        <code> {"\"source\": {\"type\": \"PYQ\", \"exam\": \"BPSC_AE\", \"year\": 2023, \"reference\": \"Q.12\"}"}</code>;
        NAT answers as <code>{"\"numerical_answer\": {\"min\": 2.45, \"max\": 2.55, \"unit\": \"kW\"}"}</code>.
      </p>
      <pre className="code-block">{JSON_EXAMPLE}</pre>
      <p className="hint">To turn a question paper PDF into questions, upload it under <Link href="/admin/documents">Documents</Link> and use “Extract questions”.</p>
    </>
  );
}

"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import MathText from "@/components/MathText";
import { ApiError } from "@/lib/auth";
import { documents, fileSize, KIND_LABEL, type Candidate, type DocumentInfo, type DocumentKind } from "@/lib/documents";
import { catalog, questions, type ExamAdmin, type ImportResult, type SubjectAdmin } from "@/lib/questions";

const LETTERS = "ABCDEFGH";

type Draft = {
  number: number;
  page: number;
  selected: boolean;
  type: "MCQ" | "MSQ" | "NAT";
  question: string;
  options: string[];
  correct: string[];
  natMin: string;
  natMax: string;
  explanation: string;
  warnings: string[];
  errors: string[];
};

function toDraft(c: Candidate): Draft {
  return {
    number: c.number, page: c.page, selected: true,
    type: c.options.length === 0 ? "NAT" : c.correct_answer.length > 1 ? "MSQ" : "MCQ",
    question: c.question, options: c.options.map((o) => o.text), correct: c.correct_answer,
    natMin: "", natMax: "", explanation: c.explanation, warnings: c.warnings, errors: [],
  };
}

function message(err: unknown, fallback: string) {
  return err instanceof ApiError ? err.message : fallback;
}

// ---------------- one candidate ----------------

function CandidateCard({ draft, pdfUrl, onChange }: { draft: Draft; pdfUrl: string; onChange: (d: Partial<Draft>) => void }) {
  const [preview, setPreview] = useState(false);
  const toggleCorrect = (letter: string, checked: boolean) => {
    if (draft.type === "MCQ") onChange({ correct: checked ? [letter] : [] });
    else onChange({ correct: checked ? [...draft.correct, letter].sort() : draft.correct.filter((l) => l !== letter) });
  };
  const setOption = (i: number, text: string) => onChange({ options: draft.options.map((o, j) => (j === i ? text : o)) });
  const removeOption = (i: number) => {
    const removed = LETTERS[i];
    // Letters after the removed option move up by one.
    const correct = draft.correct.filter((l) => l !== removed)
      .map((l) => (l > removed ? LETTERS[LETTERS.indexOf(l) - 1] : l));
    onChange({ options: draft.options.filter((_, j) => j !== i), correct });
  };

  return (
    <div className={`candidate${draft.selected ? "" : " skipped"}`} id={`q-${draft.number}-${draft.page}`}>
      <div className="head">
        <label className="check">
          <input type="checkbox" checked={draft.selected} onChange={(e) => onChange({ selected: e.target.checked })} />
          <b>Q.{draft.number}</b>
        </label>
        <a href={`${pdfUrl}#page=${draft.page}`} target="_blank" rel="noopener noreferrer">Page {draft.page}</a>
        <select aria-label="Type" value={draft.type}
          onChange={(e) => onChange({ type: e.target.value as Draft["type"], correct: e.target.value === "MCQ" ? draft.correct.slice(0, 1) : draft.correct })}>
          <option value="MCQ">MCQ</option><option value="MSQ">MSQ</option><option value="NAT">NAT</option>
        </select>
        <button type="button" className="link" onClick={() => setPreview(!preview)}>{preview ? "Hide preview" : "Preview"}</button>
      </div>
      {draft.warnings.length > 0 && <ul className="warning-list">{draft.warnings.map((w) => <li key={w}>{w}</li>)}</ul>}
      {draft.selected && (
        <>
          <label>
            Question
            <textarea value={draft.question} onChange={(e) => onChange({ question: e.target.value })} />
          </label>
          {draft.type === "NAT" ? (
            <div className="grid-3">
              <label>Answer from<input inputMode="decimal" value={draft.natMin} onChange={(e) => onChange({ natMin: e.target.value })} /></label>
              <label>Answer to (optional)<input inputMode="decimal" value={draft.natMax} onChange={(e) => onChange({ natMax: e.target.value })} /></label>
            </div>
          ) : (
            <div>
              {draft.options.map((text, i) => (
                <div className="opt" key={i}>
                  <input type={draft.type === "MCQ" ? "radio" : "checkbox"} aria-label={`Option ${LETTERS[i]} is correct`}
                    name={`correct-${draft.number}-${draft.page}`} checked={draft.correct.includes(LETTERS[i])}
                    onChange={(e) => toggleCorrect(LETTERS[i], e.target.checked)} />
                  <span className="option-letter">{LETTERS[i]}</span>
                  <div className="actions">
                    <input value={text} onChange={(e) => setOption(i, e.target.value)} aria-label={`Option ${LETTERS[i]}`} style={{ flex: 1 }} />
                    <button type="button" className="link" onClick={() => removeOption(i)} aria-label={`Remove option ${LETTERS[i]}`}>✕</button>
                  </div>
                </div>
              ))}
              {draft.options.length < LETTERS.length && (
                <button type="button" className="link" onClick={() => onChange({ options: [...draft.options, ""] })}>+ Add option</button>
              )}
            </div>
          )}
          <label>
            Explanation (optional)
            <textarea value={draft.explanation} onChange={(e) => onChange({ explanation: e.target.value })} />
          </label>
          {preview && (
            <div className="preview">
              <MathText text={draft.question} />
              {draft.type !== "NAT" && (
                <ol type="A">{draft.options.map((o, i) => <li key={i}><MathText text={o} /></li>)}</ol>
              )}
            </div>
          )}
        </>
      )}
      {draft.errors.length > 0 && <ul className="error-list">{draft.errors.map((m) => <li key={m}>{m}</li>)}</ul>}
    </div>
  );
}

// ---------------- page ----------------

export default function DocumentPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const [doc, setDoc] = useState<DocumentInfo | null>(null);
  const [meta, setMeta] = useState({ title: "", kind: "pyq_paper", exam_code: "", year: "", paper: "", notes: "" });
  const [exams, setExams] = useState<ExamAdmin[]>([]);
  const [subjects, setSubjects] = useState<SubjectAdmin[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const [drafts, setDrafts] = useState<Draft[] | null>(null);
  const [notes, setNotes] = useState<string[]>([]);
  const [batch, setBatch] = useState({ subject: "", topic: "", difficulty: "moderate", exams: [] as string[] });
  const [onlyWarnings, setOnlyWarnings] = useState(false);
  const [check, setCheck] = useState<ImportResult | null>(null);
  // A separate answer key: another uploaded PDF (kind "answer key", same exam first) or the key pasted as text.
  const [keys, setKeys] = useState<DocumentInfo[]>([]);
  const [keyDoc, setKeyDoc] = useState("");
  const [keyText, setKeyText] = useState("");

  function showDoc(d: DocumentInfo) {
    setDoc(d);
    setMeta({ title: d.title, kind: d.kind, exam_code: d.exam_code ?? "", year: d.year ? String(d.year) : "",
              paper: d.paper ?? "", notes: d.notes ?? "" });
  }

  useEffect(() => {
    documents.get(id).then((d) => {
      showDoc(d);
      setBatch((b) => ({ ...b, exams: d.exam_code ? [d.exam_code] : [] }));
    }).catch((err) => setError(message(err, "Could not load the document.")));
    documents.list({ kind: "answer_key" }).then(setKeys).catch(() => setKeys([]));
    catalog.exams().then(setExams).catch(() => setExams([]));
    catalog.subjects().then(setSubjects).catch(() => setSubjects([]));
  }, [id]);

  const subject = subjects.find((s) => s.code === batch.subject);
  const topics = useMemo(() => subject?.topics ?? [], [subject]);

  if (!doc) return error ? <p className="error">{error}</p> : <p className="muted">Loading…</p>;

  const isPdf = doc.content_type === "application/pdf";
  const pdfUrl = documents.fileUrl(doc.public_id);
  const isPyq = doc.kind === "pyq_paper" && !!doc.exam_code && !!doc.year;
  const selected = drafts?.filter((d) => d.selected) ?? [];

  async function saveMeta(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      showDoc(await documents.update(id, {
        title: meta.title, kind: meta.kind as DocumentKind, exam_code: meta.exam_code || null,
        year: meta.year ? Number(meta.year) : null, paper: meta.paper || null, notes: meta.notes || null,
      }));
      setNotice("Saved.");
    } catch (err) {
      setError(message(err, "Could not save."));
    }
  }

  async function remove() {
    if (!window.confirm(`Delete “${doc!.title}”? The file is removed from storage.`)) return;
    try {
      await documents.remove(id);
      router.replace("/admin/documents");
    } catch (err) {
      setError(message(err, "Could not delete."));
    }
  }

  async function runExtract() {
    setBusy(true);
    setError(null);
    setNotice(null);
    setCheck(null);
    try {
      const x = await documents.extract(id, { key_document: keyDoc || undefined, key_text: keyText.trim() || undefined });
      setDrafts(x.candidates.map(toDraft));
      setNotes(x.notes);
      setDoc(x.document);
    } catch (err) {
      setError(message(err, "Could not read the PDF."));
    } finally {
      setBusy(false);
    }
  }

  function change(index: number, changes: Partial<Draft>) {
    setDrafts((all) => all!.map((d, i) => (i === index ? { ...d, ...changes, errors: [] } : d)));
    setCheck(null);
  }

  function items() {
    const reference = (n: number) => (doc!.paper ? `${doc!.paper}, Q.${n}` : `Q.${n}`);
    return selected.map((d) => ({
      type: d.type,
      subject: batch.subject,
      topic: batch.topic,
      difficulty: batch.difficulty,
      exam: batch.exams,
      question: d.question,
      options: d.type === "NAT" ? [] : d.options.map((text, i) => ({ key: LETTERS[i], text })),
      correct_answer: d.type === "NAT" ? [] : d.correct,
      numerical_answer: d.type === "NAT" ? { min: d.natMin, max: d.natMax || d.natMin } : null,
      explanation: d.explanation,
      source: isPyq
        ? { type: "PYQ", exam: doc!.exam_code, year: doc!.year, reference: reference(d.number), document_id: doc!.public_id, page: d.page }
        : { type: "original", document_id: doc!.public_id, page: d.page },
    }));
  }

  async function submit(dryRun: boolean) {
    if (!batch.subject) {
      setError("Choose the subject for these questions.");
      return;
    }
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const result = await questions.importJson(doc!.original_filename, items(), dryRun);
      // Errors are numbered by position in the list we sent (first = 1).
      const byRow = new Map(result.errors.map((e) => [e.row, e.messages]));
      const warnRow = new Map(result.warnings.map((w) => [w.row, w.messages]));
      let n = 0;
      setDrafts((all) => all!.map((d) => {
        if (!d.selected) return d;
        n += 1;
        return { ...d, errors: [...(byRow.get(n) ?? []), ...(warnRow.get(n) ?? []).map((w) => `Warning: ${w}`)] };
      }));
      setCheck(result);
      if (!dryRun && result.created > 0) {
        setNotice(`${result.created} draft questions created and linked to this document.`);
        setDrafts((all) => all!.filter((d) => !d.selected));
        setCheck(null);
        setDoc(await documents.get(id));
      } else if (result.errors.length) {
        setError(`${result.errors.length} questions need fixing (marked in red below).`);
      }
    } catch (err) {
      setError(message(err, "Could not check the questions."));
    } finally {
      setBusy(false);
    }
  }

  const visible = (drafts ?? []).map((d, i) => [d, i] as const).filter(([d]) => !onlyWarnings || d.warnings.length || d.errors.length);
  const canCreate = check?.dry_run && check.errors.length === 0 && check.rows === selected.length && selected.length > 0;

  return (
    <>
      <p className="muted breadcrumb"><Link href="/admin/documents">Documents</Link> › {doc.title}</p>
      <h1>{doc.title}</h1>
      <p className="muted">
        {KIND_LABEL[doc.kind]} · {doc.original_filename} · {fileSize(doc.size_bytes)}
        {doc.page_count ? ` · ${doc.page_count} pages` : ""} · {doc.question_count} questions made from it
      </p>
      <div className="actions">
        <a className="button secondary" href={pdfUrl} target="_blank" rel="noopener noreferrer">{isPdf ? "Open PDF" : "Download"}</a>
        {doc.question_count === 0 && <button className="button danger" onClick={remove}>Delete</button>}
      </div>

      <details className="card">
        <summary>Details</summary>
        <form className="form" onSubmit={saveMeta}>
          <div className="grid-3">
            <label>Title<input required minLength={2} maxLength={300} value={meta.title} onChange={(e) => setMeta({ ...meta, title: e.target.value })} /></label>
            <label>
              Kind
              <select value={meta.kind} onChange={(e) => setMeta({ ...meta, kind: e.target.value })}>
                {Object.entries(KIND_LABEL).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
              </select>
            </label>
            <label>
              Examination
              <select value={meta.exam_code} onChange={(e) => setMeta({ ...meta, exam_code: e.target.value })}>
                <option value="">Not exam-specific</option>
                {exams.map((x) => <option key={x.code} value={x.code}>{x.short_name}</option>)}
              </select>
            </label>
            <label>Year<input type="number" min="1980" max="2100" value={meta.year} onChange={(e) => setMeta({ ...meta, year: e.target.value })} /></label>
            <label>Paper / set<input maxLength={100} value={meta.paper} onChange={(e) => setMeta({ ...meta, paper: e.target.value })} /></label>
          </div>
          <label>Notes<input maxLength={5000} value={meta.notes} onChange={(e) => setMeta({ ...meta, notes: e.target.value })} /></label>
          <div className="actions"><button className="button small">Save details</button></div>
        </form>
      </details>

      {error && <p className="error" role="alert">{error}</p>}
      {notice && <div className="notice" role="status">{notice} <Link href="/admin/questions?status=draft">Open the drafts</Link></div>}

      {isPdf && (
        <section>
          <h2>Questions from this paper</h2>
          <p className="muted">
            Reads the PDF’s text (scanned pages with text recognition) and finds numbered questions, options and answers. Nothing is saved until you
            create drafts, and every draft still goes through review before students see it.
            {doc.last_extracted_at && ` Last read ${new Date(doc.last_extracted_at).toLocaleString("en-IN")}.`}
          </p>
          <div className="card form compact key-pick">
            <label>Answer key (optional)
              <select value={keyDoc} onChange={(e) => setKeyDoc(e.target.value)}>
                <option value="">None, or the answers are in the paper</option>
                {[...keys].filter((k) => k.public_id !== doc.public_id && k.content_type === "application/pdf")
                  .sort((a, b) => Number(b.exam_code === doc.exam_code && b.year === doc.year)
                    - Number(a.exam_code === doc.exam_code && a.year === doc.year))
                  .map((k) => <option key={k.public_id} value={k.public_id}>
                    {k.title}{k.year ? ` · ${k.year}` : ""}{k.paper ? ` · ${k.paper}` : ""}</option>)}
              </select>
            </label>
            <label>…or paste the key
              <textarea rows={2} maxLength={50000} value={keyText} onChange={(e) => setKeyText(e.target.value)}
                        placeholder={"1 B  2 C  3 A …  or a table: Q.No. 1 2 3 / Ans. B C A"} />
            </label>
            <p className="muted small">Upload the official key as a document of kind “Answer key” to pick it here.
              Answers are matched by question number; every answer filled in or changed by the key is flagged
              on the question. Scanned papers and keys are read with text recognition (OCR).</p>
          </div>
          <button className="button" disabled={busy} onClick={runExtract}>
            {busy && !drafts ? "Reading the PDF…" : drafts ? "Read again (discards edits)" : "Extract questions"}
          </button>

          {notes.length > 0 && <ul className="hint">{notes.map((n) => <li key={n}>{n}</li>)}</ul>}

          {drafts && drafts.length > 0 && (
            <>
              <div className="card form">
                <h3>For all selected questions</h3>
                <div className="grid-3">
                  <label>
                    Subject (required)
                    <select required value={batch.subject} onChange={(e) => { setBatch({ ...batch, subject: e.target.value, topic: "" }); setCheck(null); }}>
                      <option value="">Choose…</option>
                      {subjects.map((s) => <option key={s.code} value={s.code}>{s.name}</option>)}
                    </select>
                  </label>
                  <label>
                    Topic (optional)
                    <select value={batch.topic} onChange={(e) => { setBatch({ ...batch, topic: e.target.value }); setCheck(null); }}>
                      <option value="">Set later</option>
                      {topics.map((t) => <option key={t.id} value={t.code}>{t.name}</option>)}
                    </select>
                  </label>
                  <label>
                    Difficulty
                    <select value={batch.difficulty} onChange={(e) => { setBatch({ ...batch, difficulty: e.target.value }); setCheck(null); }}>
                      <option value="easy">Easy</option><option value="moderate">Moderate</option><option value="difficult">Difficult</option>
                    </select>
                  </label>
                </div>
                <fieldset>
                  <legend>Use in examinations</legend>
                  <div className="check-list">
                    {exams.map((x) => (
                      <label key={x.code}>
                        <input type="checkbox" checked={batch.exams.includes(x.code)} onChange={(e) => {
                          setBatch({ ...batch, exams: e.target.checked ? [...batch.exams, x.code] : batch.exams.filter((c) => c !== x.code) });
                          setCheck(null);
                        }} /> {x.short_name}
                      </label>
                    ))}
                  </div>
                </fieldset>
                <p className="hint">
                  {isPyq
                    ? `Saved as previous-year questions of ${doc.exam_code} ${doc.year}, with the question number and page.`
                    : "Saved as original questions linked to this document. Set the exam and year in Details to mark them as previous-year questions."}
                </p>
                <div className="actions">
                  <button type="button" className="link" onClick={() => setDrafts(drafts.map((d) => ({ ...d, selected: true })))}>Select all</button>
                  <button type="button" className="link" onClick={() => setDrafts(drafts.map((d) => ({ ...d, selected: false })))}>Select none</button>
                  <label className="check"><input type="checkbox" checked={onlyWarnings} onChange={(e) => setOnlyWarnings(e.target.checked)} /> Show only questions with warnings</label>
                </div>
              </div>

              {visible.map(([d, i]) => (
                <CandidateCard key={`${d.number}-${d.page}-${i}`} draft={d} pdfUrl={pdfUrl} onChange={(c) => change(i, c)} />
              ))}

              <div className="sticky-actions">
                <span>{selected.length} of {drafts.length} selected</span>
                <button className="button secondary" disabled={busy || selected.length === 0} onClick={() => submit(true)}>
                  {busy ? "Checking…" : "Check"}
                </button>
                <button className="button" disabled={busy || !canCreate} onClick={() => submit(false)}
                  title={canCreate ? undefined : "Check first; every selected question must pass"}>
                  Create {selected.length} drafts
                </button>
                {check?.dry_run && check.errors.length === 0 && <span className="hint">All {check.rows} pass the checks.</span>}
              </div>
            </>
          )}
        </section>
      )}
    </>
  );
}

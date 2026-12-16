"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import MathText from "@/components/MathText";
import QuestionReports from "@/components/QuestionReports";
import { ApiError } from "@/lib/auth";
import {
  catalog, flattenTopics, questions, STATUS_LABEL,
  type Difficulty, type ExamAdmin, type Option, type Question, type QuestionInput, type QuestionType,
  type Revision, type StatusAction, type SubjectAdmin,
} from "@/lib/questions";

const LETTERS = "ABCDEFGH";
const MAX_OPTIONS = 8;

const EMPTY: QuestionInput = {
  type: "MCQ",
  stem: "",
  options: [0, 1, 2, 3].map(() => ({ content: "", is_correct: false })),
  nat_answer_min: null,
  nat_answer_max: null,
  nat_unit: null,
  solution: null,
  difficulty: "moderate",
  is_numerical: null,
  default_marks: "1",
  subject_id: 0,
  topic_id: null,
  exam_codes: [],
  source: "original",
  pyq_exam_code: null,
  pyq_year: null,
  pyq_reference: null,
  code: null,
  source_document_id: null,
  source_page: null,
};

function fromQuestion(q: Question): QuestionInput {
  return {
    type: q.type, stem: q.stem, options: q.options.map(({ content, is_correct }) => ({ content, is_correct })),
    nat_answer_min: q.nat_answer_min, nat_answer_max: q.nat_answer_max, nat_unit: q.nat_unit,
    solution: q.solution, difficulty: q.difficulty, is_numerical: q.is_numerical, default_marks: String(Number(q.default_marks)),
    subject_id: q.subject_id, topic_id: q.topic_id, exam_codes: q.exam_codes, source: q.source,
    pyq_exam_code: q.pyq_exam_code, pyq_year: q.pyq_year, pyq_reference: q.pyq_reference,
    source_document_id: q.source_document_id, source_page: q.source_page,
  };
}

const ACTIONS: Record<string, { action: StatusAction; label: string; style?: string }[]> = {
  draft: [{ action: "submit", label: "Submit for review" }, { action: "archive", label: "Archive", style: "danger" }],
  in_review: [
    { action: "publish", label: "Publish" },
    { action: "reject", label: "Send back to draft", style: "secondary" },
    { action: "archive", label: "Archive", style: "danger" },
  ],
  published: [{ action: "archive", label: "Archive", style: "danger" }],
  archived: [{ action: "restore", label: "Restore as draft" }],
};

/** Textarea with "Insert image" (upload) and a live preview of Markdown + LaTeX. */
function RichField({ label, value, onChange, required, hint }: {
  label: string; value: string; onChange: (v: string) => void; required?: boolean; hint?: string;
}) {
  const fileRef = useRef<HTMLInputElement>(null);
  const areaRef = useRef<HTMLTextAreaElement>(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function insertImage(file: File) {
    setUploading(true);
    setError(null);
    try {
      const alt = window.prompt("Short description of the image (for screen readers):", "diagram") ?? "diagram";
      const { markdown } = await questions.uploadImage(file, alt);
      const at = areaRef.current?.selectionStart ?? value.length;
      onChange(`${value.slice(0, at)}\n${markdown}\n${value.slice(at)}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Upload failed.");
    } finally {
      setUploading(false);
      if (fileRef.current) fileRef.current.value = "";
    }
  }

  return (
    <div>
      <label>
        {label}
        <textarea ref={areaRef} required={required} value={value} onChange={(e) => onChange(e.target.value)} />
      </label>
      <div className="actions">
        <span className="hint">{hint ?? "Markdown; equations as $x^2$ or $$\\frac{a}{b}$$."}</span>
        <button type="button" className="link" disabled={uploading} onClick={() => fileRef.current?.click()}>
          {uploading ? "Uploading…" : "Insert image"}
        </button>
        <input ref={fileRef} type="file" accept="image/png,image/jpeg,image/gif,image/webp" hidden
          onChange={(e) => e.target.files?.[0] && insertImage(e.target.files[0])} />
      </div>
      {error && <p className="error" role="alert">{error}</p>}
      {value.trim() && (
        <div className="preview"><div className="label">Preview</div><MathText text={value} /></div>
      )}
    </div>
  );
}

export default function QuestionEditor({ id }: { id?: string }) {
  const router = useRouter();
  const [subjects, setSubjects] = useState<SubjectAdmin[] | null>(null);
  const [exams, setExams] = useState<ExamAdmin[]>([]);
  const [question, setQuestion] = useState<Question | null>(null);
  const [form, setForm] = useState<QuestionInput>(EMPTY);
  const [changeNote, setChangeNote] = useState("");
  const [revisions, setRevisions] = useState<Revision[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [warnings, setWarnings] = useState<string[]>([]);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [dirty, setDirty] = useState(false);

  useEffect(() => {
    catalog.subjects().then(setSubjects).catch(() => setSubjects([]));
    catalog.exams().then(setExams).catch(() => setExams([]));
  }, []);

  useEffect(() => {
    if (!id) return;
    questions.get(id).then((q) => { setQuestion(q); setForm(fromQuestion(q)); }).catch((err) =>
      setError(err instanceof ApiError ? err.message : "Could not load the question."));
  }, [id]);

  function update(changes: Partial<QuestionInput>) {
    setForm((f) => ({ ...f, ...changes }));
    setDirty(true);
  }

  function setType(type: QuestionType) {
    if (type === "NAT") return update({ type, options: [] });
    const options = form.options.length >= 2 ? form.options : EMPTY.options;
    // MCQ keeps at most one correct option.
    let seen = false;
    update({
      type,
      options: type === "MCQ" ? options.map((o) => ({ ...o, is_correct: o.is_correct && !seen && (seen = true) })) : options,
      nat_answer_min: null, nat_answer_max: null, nat_unit: null,
    });
  }

  function setOption(index: number, changes: Partial<Option>) {
    update({
      options: form.options.map((o, i) => {
        if (i === index) return { ...o, ...changes };
        // Choosing a correct MCQ option clears the others.
        if (changes.is_correct && form.type === "MCQ") return { ...o, is_correct: false };
        return o;
      }),
    });
  }

  async function save(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const body = { ...form, change_note: changeNote || null };
      const saved = question ? await questions.update(question.public_id, body) : await questions.create(body);
      setWarnings(saved.warnings);
      setDirty(false);
      setChangeNote("");
      setRevisions(null);
      if (!question) {
        router.replace(`/admin/questions/${saved.public_id}`);
        return;
      }
      setQuestion(saved);
      setForm(fromQuestion(saved));
      setNotice(`Saved as version ${saved.version}.`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save.");
    } finally {
      setBusy(false);
    }
  }

  async function runAction(action: StatusAction) {
    if (!question) return;
    if (dirty) {
      setError("Save your changes first.");
      return;
    }
    let note: string | undefined;
    if (action === "reject") {
      note = window.prompt("What needs to change? (shown to the author)") ?? undefined;
      if (!note) return;
    }
    if (action === "archive" && !window.confirm("Archive this question? It will no longer be used in tests.")) return;
    setBusy(true);
    setError(null);
    try {
      const q = await questions.changeStatus(question.public_id, action, note);
      setQuestion(q);
      setNotice(`Now ${STATUS_LABEL[q.status].toLowerCase()}.`);
      setWarnings([]);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not change the status.");
    } finally {
      setBusy(false);
    }
  }

  if (!subjects || (id && !question && !error)) return <p className="muted">Loading…</p>;
  if (id && !question) return <p className="error">{error}</p>;

  const subject = subjects.find((s) => s.id === form.subject_id);
  const choice = form.type !== "NAT";
  const locked = question?.status === "archived";

  return (
    <>
      <p className="muted breadcrumb"><Link href="/admin/questions">Question bank</Link> › {question ? "Edit" : "New question"}</p>
      <div className="row">
        <h1>{question ? "Edit question" : "New question"}</h1>
        {question && (
          <div className="actions">
            <code className="qcode">{question.code}</code>
            <span className={`badge ${question.status}`}>{STATUS_LABEL[question.status]}</span>
            <span className="muted">Version {question.version}</span>
          </div>
        )}
      </div>
      {question?.review_note && <div className="notice"><b>Sent back by reviewer:</b> {question.review_note}</div>}
      {question?.status === "published" && (
        <div className="notice">This question is published. Saving changes sends it back to review.</div>
      )}
      {locked && <div className="notice">Archived questions cannot be edited. Restore it first.</div>}

      <form className="editor" onSubmit={save}>
        <fieldset disabled={locked}>
          <legend>Classification</legend>
          <div className="grid-3">
            <label>
              Type
              <select value={form.type} onChange={(e) => setType(e.target.value as QuestionType)}>
                <option value="MCQ">MCQ – one correct option</option>
                <option value="MSQ">MSQ – one or more correct</option>
                <option value="NAT">NAT – numerical answer</option>
              </select>
            </label>
            <label>
              Subject
              <select required value={form.subject_id || ""} onChange={(e) => update({ subject_id: Number(e.target.value), topic_id: null })}>
                <option value="" disabled>Choose…</option>
                {subjects.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
              </select>
            </label>
            <label>
              Topic / subtopic
              <select value={form.topic_id ?? ""} onChange={(e) => update({ topic_id: e.target.value ? Number(e.target.value) : null })}>
                <option value="">— none yet —</option>
                {subject && flattenTopics(subject.topics).map((t) => <option key={t.id} value={t.id}>{t.label}</option>)}
              </select>
            </label>
            <label>
              Difficulty
              <select value={form.difficulty} onChange={(e) => update({ difficulty: e.target.value as Difficulty })}>
                <option value="easy">Easy</option><option value="moderate">Moderate</option><option value="difficult">Difficult</option>
              </select>
            </label>
            <label>
              Kind
              <select disabled={form.type === "NAT"} title="Numerical: answering needs a calculation. Tests can keep a set share of each."
                value={form.type === "NAT" ? "numerical" : form.is_numerical == null ? "" : form.is_numerical ? "numerical" : "theory"}
                onChange={(e) => update({ is_numerical: e.target.value === "" ? null : e.target.value === "numerical" })}>
                <option value="">Detect automatically</option>
                <option value="theory">Theory</option>
                <option value="numerical">Numerical (calculation)</option>
              </select>
            </label>
            <label>
              Marks
              <input type="number" min="0.25" max="100" step="0.25" required value={form.default_marks}
                onChange={(e) => update({ default_marks: e.target.value })} />
            </label>
          </div>
          <p className="hint">Examinations this question suits:</p>
          <div className="check-list">
            {exams.filter((x) => x.is_active).map((x) => (
              <label key={x.code}>
                <input type="checkbox" checked={form.exam_codes.includes(x.code)} onChange={(e) => update({
                  exam_codes: e.target.checked ? [...form.exam_codes, x.code] : form.exam_codes.filter((c) => c !== x.code),
                })} />
                {x.short_name}
              </label>
            ))}
          </div>
        </fieldset>

        <fieldset disabled={locked}>
          <legend>Question</legend>
          <RichField label="Question text" required value={form.stem} onChange={(stem) => update({ stem })} />
        </fieldset>

        {choice ? (
          <fieldset disabled={locked}>
            <legend>Options {form.type === "MCQ" ? "(mark the one correct answer)" : "(tick every correct answer)"}</legend>
            {form.options.map((o, i) => (
              <div className="option-row" key={i}>
                <span className="option-letter">{LETTERS[i]}</span>
                <input type={form.type === "MCQ" ? "radio" : "checkbox"} name="correct" aria-label={`Option ${LETTERS[i]} is correct`}
                  checked={o.is_correct} onChange={(e) => setOption(i, { is_correct: e.target.checked })} />
                <div>
                  <textarea aria-label={`Option ${LETTERS[i]}`} value={o.content} onChange={(e) => setOption(i, { content: e.target.value })} />
                  {/\$|!\[/.test(o.content) && <div className="preview"><MathText text={o.content} /></div>}
                </div>
                <button type="button" className="link" disabled={form.options.length <= 2}
                  onClick={() => update({ options: form.options.filter((_, j) => j !== i) })}>Remove</button>
              </div>
            ))}
            {form.options.length < MAX_OPTIONS && (
              <button type="button" className="link" onClick={() => update({ options: [...form.options, { content: "", is_correct: false }] })}>
                + Add option
              </button>
            )}
          </fieldset>
        ) : (
          <fieldset disabled={locked}>
            <legend>Numerical answer</legend>
            <div className="grid-3">
              <label>
                Lowest accepted
                <input inputMode="decimal" required value={form.nat_answer_min ?? ""} onChange={(e) => update({ nat_answer_min: e.target.value || null })} />
              </label>
              <label>
                Highest accepted
                <input inputMode="decimal" required value={form.nat_answer_max ?? ""} onChange={(e) => update({ nat_answer_max: e.target.value || null })} />
              </label>
              <label>
                Unit (optional)
                <input maxLength={40} value={form.nat_unit ?? ""} onChange={(e) => update({ nat_unit: e.target.value || null })} />
              </label>
            </div>
            <p className="hint">For an exact answer enter the same number twice. For GATE-style answers give the accepted range, e.g. 2.45 to 2.55.</p>
          </fieldset>
        )}

        <fieldset disabled={locked}>
          <legend>Solution</legend>
          <RichField label="Worked solution (shown after the test)" value={form.solution ?? ""}
            onChange={(v) => update({ solution: v || null })} />
        </fieldset>

        <fieldset disabled={locked}>
          <legend>Source</legend>
          <div className="check-list">
            <label><input type="radio" checked={form.source === "original"} onChange={() => update({ source: "original" })} /> Original question</label>
            <label><input type="radio" checked={form.source === "previous_year"} onChange={() => update({ source: "previous_year" })} /> Previous-year question</label>
            <label><input type="radio" checked={form.source === "ai_generated"} onChange={() => update({ source: "ai_generated" })} /> AI-generated</label>
          </div>
          {form.source === "ai_generated" && (
            <p className="hint">AI-generated questions need a worked solution, and a subject expert should check the answer before publishing.</p>
          )}
          {!question && (
            <label>
              Question ID (optional)
              <input maxLength={40} placeholder="Left empty: the next free ID, e.g. AG-SWCE-0001" value={form.code ?? ""}
                onChange={(e) => update({ code: e.target.value.toUpperCase() || null })} />
            </label>
          )}
          {question?.source_document_id && (
            <p className="hint">
              Taken from{" "}
              <Link href={`/admin/documents/${question.source_document_id}`}>{question.source_document_title}</Link>
              {question.source_page && <>, page {question.source_page} (<a href={`/api/v1/admin/documents/${question.source_document_id}/file#page=${question.source_page}`} target="_blank" rel="noopener noreferrer">open the PDF</a>)</>}.
            </p>
          )}
          {form.source === "previous_year" && (
            <div className="grid-3">
              <label>
                Examination
                <select required value={form.pyq_exam_code ?? ""} onChange={(e) => update({ pyq_exam_code: e.target.value || null })}>
                  <option value="" disabled>Choose…</option>
                  {exams.map((x) => <option key={x.code} value={x.code}>{x.short_name}</option>)}
                </select>
              </label>
              <label>
                Year
                <input type="number" min="1980" max={new Date().getFullYear()} required value={form.pyq_year ?? ""}
                  onChange={(e) => update({ pyq_year: e.target.value ? Number(e.target.value) : null })} />
              </label>
              <label>
                Reference (optional)
                <input maxLength={200} placeholder="e.g. Q.34" value={form.pyq_reference ?? ""}
                  onChange={(e) => update({ pyq_reference: e.target.value || null })} />
              </label>
            </div>
          )}
        </fieldset>

        {question && !locked && (
          <label>
            What changed? (optional, kept in the history)
            <input maxLength={500} value={changeNote} onChange={(e) => setChangeNote(e.target.value)} />
          </label>
        )}

        {warnings.length > 0 && <ul className="warning-list">{warnings.map((w) => <li key={w}>{w}</li>)}</ul>}
        {error && <p className="error" role="alert">{error}</p>}
        {notice && <p className="hint" role="status">{notice}</p>}

        <div className="sticky-actions">
          {!locked && (
            <button className="button" disabled={busy}>{busy ? "Saving…" : question ? "Save changes" : "Save as draft"}</button>
          )}
          {question && ACTIONS[question.status].map((a) => (
            <button type="button" key={a.action} className={`button ${a.style ?? "secondary"}`} disabled={busy}
              onClick={() => runAction(a.action)}>{a.label}</button>
          ))}
          {dirty && <span className="muted">Unsaved changes</span>}
        </div>
      </form>

      {question && <QuestionReports publicId={question.public_id} published={question.status === "published"} />}

      {question && (
        <details onToggle={(e) => (e.target as HTMLDetailsElement).open && !revisions &&
          questions.revisions(question.public_id).then(setRevisions).catch(() => setRevisions([]))}>
          <summary>History ({question.version} version{question.version > 1 ? "s" : ""})</summary>
          {!revisions ? <p className="muted">Loading…</p> : (
            <ul>
              {revisions.map((r) => (
                <li key={r.version}>
                  Version {r.version} · {new Date(r.created_at).toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short" })}
                  {r.change_note && <> · {r.change_note}</>}
                </li>
              ))}
            </ul>
          )}
        </details>
      )}
    </>
  );
}

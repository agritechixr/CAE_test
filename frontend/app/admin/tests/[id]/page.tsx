"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { ApiError } from "@/lib/auth";
import { questions, type QuestionSummary } from "@/lib/questions";
import { adminTests, KIND_LABEL, num, type AdminTest, type MarkingScheme, type TestDetails } from "@/lib/tests";

type Row = { question_id: string; code: string; type: string; numerical: boolean; stem: string; subject: string; status: string; marks: string; negative: string };
type Section = { name: string; scheme: string; rows: Row[] };

const toLocal = (iso: string | null) => {
  if (!iso) return "";
  const d = new Date(iso);
  const p = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}T${p(d.getHours())}:${p(d.getMinutes())}`;
};
const fromLocal = (v: string) => (v ? new Date(v).toISOString() : null);
const plain = (s: string) => s.replace(/[$*_`#>|]/g, "").replace(/!\[[^\]]*\]\([^)]*\)/g, "[image]");

function sectionsOf(t: AdminTest): Section[] {
  return t.sections.map((s) => ({
    name: s.name, scheme: s.marking_scheme_code,
    rows: s.questions.map((q) => ({ question_id: q.question_id, code: q.code, type: q.type, numerical: q.is_numerical, stem: q.stem, subject: q.subject_name,
                                    status: q.question_status, marks: String(Number(q.marks)), negative: q.negative_marks_override ?? "" })),
  }));
}

function Picker({ exam, used, onAdd }: { exam: string; used: Set<string>; onAdd: (q: QuestionSummary) => void }) {
  const [q, setQ] = useState("");
  const [onlyExam, setOnlyExam] = useState(true);
  const [found, setFound] = useState<QuestionSummary[] | null>(null);
  async function search(e?: React.FormEvent) {
    e?.preventDefault();
    const page = await questions.list({ status: "published", q, exam: onlyExam ? exam : undefined, page_size: 50 });
    setFound(page.items);
  }
  return (
    <div className="card">
      <form className="filters" onSubmit={search}>
        <input placeholder="Search published questions (words or AG-… ID)" value={q} onChange={(e) => setQ(e.target.value)} />
        <label className="check small"><input type="checkbox" checked={onlyExam} onChange={(e) => setOnlyExam(e.target.checked)} /> Tagged for this exam</label>
        <button className="button small">Search</button>
      </form>
      {found && (found.length === 0 ? <p className="muted">No published questions match.</p> : (
        <table>
          <tbody>
            {found.map((x) => (
              <tr key={x.public_id}>
                <td><code className="qcode">{x.code}</code> {plain(x.stem).slice(0, 120)}</td>
                <td>{x.type}</td>
                <td className="muted small">{x.subject_name}</td>
                <td>{used.has(x.public_id) ? <span className="muted small">In test</span>
                  : <button type="button" className="link" onClick={() => onAdd(x)}>Add</button>}</td>
              </tr>
            ))}
          </tbody>
        </table>
      ))}
    </div>
  );
}

export default function AdminTestPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const [test, setTest] = useState<AdminTest | null>(null);
  const [details, setDetails] = useState<TestDetails | null>(null);
  const [sections, setSections] = useState<Section[]>([]);
  const [schemes, setSchemes] = useState<MarkingScheme[]>([]);
  const [dirty, setDirty] = useState(false);
  const [warnings, setWarnings] = useState<string[]>([]);
  const [pickerFor, setPickerFor] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  function show(t: AdminTest) {
    setTest(t);
    setDetails({ title: t.title, exam_code: t.exam_code, kind: t.kind, pattern_id: t.pattern_id, subject_code: t.subject_code,
                 topic_id: t.topic_id, pyq_year: t.pyq_year, paper: t.paper ?? null, duration_minutes: t.duration_minutes, instructions: t.instructions,
                 is_free: t.is_free, release_at: t.release_at, answer_key_release_at: t.answer_key_release_at });
    setSections(sectionsOf(t));
    setDirty(false);
    if (t.warnings.length) setWarnings(t.warnings);
  }

  useEffect(() => {
    adminTests.get(id).then((t) => {
      show(t);
      const saved = sessionStorage.getItem(`test-warnings:${id}`);
      if (saved) { setWarnings(JSON.parse(saved)); sessionStorage.removeItem(`test-warnings:${id}`); }
    }).catch((err) => setError(err instanceof ApiError ? err.message : "Could not load the test."));
    adminTests.schemes().then(setSchemes).catch(() => {});
  }, [id]);

  async function run(label: string, action: () => Promise<AdminTest | void>) {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const t = await action();
      if (t) { show(t); setWarnings(t.warnings); }
      setNotice(label);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Something went wrong.");
    } finally {
      setBusy(false);
    }
  }

  if (!test || !details) return error ? <p className="error">{error}</p> : <p className="muted">Loading…</p>;
  const draft = test.status === "draft";
  const used = new Set(sections.flatMap((s) => s.rows.map((r) => r.question_id)));
  const total = sections.reduce((sum, s) => sum + s.rows.reduce((a, r) => a + (Number(r.marks) || 0), 0), 0);
  const count = sections.reduce((n, s) => n + s.rows.length, 0);

  const edit = (si: number, change: (s: Section) => Section) => {
    setSections(sections.map((s, i) => (i === si ? change(s) : s)));
    setDirty(true);
  };
  const move = (si: number, ri: number, by: number) => edit(si, (s) => {
    const rows = [...s.rows];
    const [r] = rows.splice(ri, 1);
    rows.splice(Math.max(0, Math.min(rows.length, ri + by)), 0, r);
    return { ...s, rows };
  });

  const saveSections = () => run("Questions saved.", () => adminTests.setSections(test.id, {
    sections: sections.map((s) => ({
      name: s.name, marking_scheme_code: s.scheme,
      questions: s.rows.map((r) => ({ question_id: r.question_id, marks: r.marks, negative_marks_override: r.negative || null })),
    })),
  }));

  return (
    <>
      <p className="muted breadcrumb"><Link href="/admin/tests">Mock tests</Link> › {test.title}</p>
      <div className="row-between">
        <h1>{test.title}</h1>
        <span className={`badge ${test.status}`}>{test.status}</span>
      </div>
      <p className="muted">
        {KIND_LABEL[test.kind]} · {test.exam_name} · {count} questions · {num(total)} marks · {test.duration_minutes} min · {test.attempt_count} attempts
      </p>
      {test.demo_of_id && (
        <div className="notice">This is an old short demo of <Link href={`/admin/tests/${test.demo_of_id}`}>its full test</Link>.
          Short demos were replaced by one complete free test per section; students keep their results.</div>
      )}

      <div className="actions">
        {draft && <button className="button" disabled={busy || dirty} title={dirty ? "Save the questions first" : undefined}
          onClick={() => run("Published: students can take it now (or from its opening time).", () => adminTests.action(test.id, "publish"))}>Publish</button>}
        {test.status === "published" && test.attempt_count === 0 &&
          <button className="button secondary" disabled={busy} onClick={() => run("Back to draft.", () => adminTests.action(test.id, "unpublish"))}>Unpublish</button>}
        <Link className="button secondary" href={`/admin/tests/${test.id}/review`}>Review questions and answers</Link>
        {test.status === "published" && (
          <Link className="button secondary" href={`/student/tests/${test.slug}`} target="_blank"
                title="Take it as a student would; admins can open every test without buying a pack">Open as a student ↗</Link>
        )}
        {test.status === "published" &&
          <button className="button danger" disabled={busy} onClick={() => window.confirm("Archive? Students will no longer see it; results stay.") && run("Archived.", () => adminTests.action(test.id, "archive"))}>Archive</button>}
        {draft && test.attempt_count === 0 &&
          <button className="button danger" disabled={busy} onClick={async () => {
            if (!window.confirm("Delete this draft test?")) return;
            await run("Deleted.", () => adminTests.remove(test.id));
            router.replace("/admin/tests");
          }}>Delete</button>}
      </div>

      {warnings.length > 0 && <ul className="warning-list">{warnings.map((w) => <li key={w}>{w}</li>)}</ul>}
      {error && <p className="error" role="alert">{error}</p>}
      {notice && <p className="hint" role="status">{notice}</p>}

      <details className="card" open={draft}>
        <summary>Details and timing</summary>
        <form className="form" onSubmit={(e) => { e.preventDefault(); run("Details saved.", () => adminTests.update(test.id, details)); }}>
          <div className="grid-3">
            <label>Title<input required minLength={3} maxLength={300} value={details.title} onChange={(e) => setDetails({ ...details, title: e.target.value })} /></label>
            {details.kind === "previous_year" && (
              <label>Paper <span className="hint">(groups the exam's past papers, e.g. Agronomy)</span>
                <input maxLength={120} placeholder="The exam's main paper" value={details.paper ?? ""}
                  onChange={(e) => setDetails({ ...details, paper: e.target.value || null })} /></label>
            )}
            <label>Duration (minutes)<input type="number" min="1" max="600" required disabled={!draft} value={details.duration_minutes}
              onChange={(e) => setDetails({ ...details, duration_minutes: Number(e.target.value) })} /></label>
            <label>Opens at (optional)<input type="datetime-local" value={toLocal(details.release_at)}
              onChange={(e) => setDetails({ ...details, release_at: fromLocal(e.target.value) })} /></label>
            <label>Answers and scores shown from (optional)<input type="datetime-local" value={toLocal(details.answer_key_release_at)}
              onChange={(e) => setDetails({ ...details, answer_key_release_at: fromLocal(e.target.value) })} /></label>
          </div>
          <label className="check"><input type="checkbox" checked={details.is_free} onChange={(e) => setDetails({ ...details, is_free: e.target.checked })} /> Free test <span className="hint">(each exam has one free test per section: previous-year, full mock, topic-wise; students take it after logging in)</span></label>
          <label>Instructions (Markdown)<textarea rows={4} maxLength={20000} value={details.instructions ?? ""}
            onChange={(e) => setDetails({ ...details, instructions: e.target.value || null })} /></label>
          <p className="hint">Empty "answers shown from": students see their score, answers and solutions right after submitting.</p>
          <div className="actions"><button className="button small" disabled={busy}>Save details</button></div>
        </form>
      </details>

      <h2>Sections and questions</h2>
      {!draft && <p className="hint">This test is {test.status}: its questions are frozen. {test.attempt_count === 0 && test.status === "published" ? "Unpublish it to change them." : ""}</p>}
      {sections.map((s, si) => (
        <section key={si} className="card section-edit">
          <div className="grid-3">
            <label>Section name<input disabled={!draft} value={s.name} onChange={(e) => edit(si, (x) => ({ ...x, name: e.target.value }))} /></label>
            <label>
              Marking scheme
              <select disabled={!draft} value={s.scheme} onChange={(e) => edit(si, (x) => ({ ...x, scheme: e.target.value }))}>
                {schemes.map((m) => <option key={m.code} value={m.code}>{m.name}</option>)}
              </select>
            </label>
            <div className="muted small">
              {s.rows.length} questions · {num(s.rows.reduce((a, r) => a + (Number(r.marks) || 0), 0))} marks
              {s.rows.length > 0 && <> · {s.rows.filter((r) => !r.numerical).length} theory, {s.rows.filter((r) => r.numerical).length} numerical
                ({Math.round((100 * s.rows.filter((r) => r.numerical).length) / s.rows.length)}% numerical)</>}
            </div>
          </div>
          {s.rows.length > 0 && (
            <div className="table-wrap">
              <table>
                <thead><tr><th>#</th><th>Question</th><th>Type</th><th>Marks</th><th>Negative (override)</th>{draft && <th></th>}</tr></thead>
                <tbody>
                  {s.rows.map((r, ri) => (
                    <tr key={r.question_id}>
                      <td>{ri + 1}</td>
                      <td><code className="qcode">{r.code}</code> {plain(r.stem).slice(0, 110)}<br /><span className="muted small">{r.subject}{r.status !== "published" && <b className="error"> · {r.status}</b>}</span></td>
                      <td>{r.type}<br /><span className="muted small">{r.numerical ? "numerical" : "theory"}</span></td>
                      <td><input className="narrow" disabled={!draft} inputMode="decimal" value={r.marks}
                        onChange={(e) => edit(si, (x) => ({ ...x, rows: x.rows.map((y, j) => (j === ri ? { ...y, marks: e.target.value } : y)) }))} /></td>
                      <td><input className="narrow" disabled={!draft} inputMode="decimal" placeholder="scheme" value={r.negative}
                        onChange={(e) => edit(si, (x) => ({ ...x, rows: x.rows.map((y, j) => (j === ri ? { ...y, negative: e.target.value } : y)) }))} /></td>
                      {draft && (
                        <td className="nowrap">
                          <button type="button" className="link" aria-label="Move up" onClick={() => move(si, ri, -1)}>↑</button>
                          <button type="button" className="link" aria-label="Move down" onClick={() => move(si, ri, 1)}>↓</button>
                          <button type="button" className="link" aria-label="Remove" onClick={() => edit(si, (x) => ({ ...x, rows: x.rows.filter((_, j) => j !== ri) }))}>✕</button>
                        </td>
                      )}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          {draft && (
            <div className="actions">
              <button type="button" className="link" onClick={() => setPickerFor(pickerFor === si ? null : si)}>{pickerFor === si ? "Close" : "+ Add questions"}</button>
              {sections.length > 1 && <button type="button" className="link" onClick={() => { setSections(sections.filter((_, i) => i !== si)); setDirty(true); }}>Remove section</button>}
            </div>
          )}
          {draft && pickerFor === si && (
            <Picker exam={test.exam_code} used={used} onAdd={(q) => edit(si, (x) => ({
              ...x, rows: [...x.rows, { question_id: q.public_id, code: q.code, type: q.type, numerical: q.is_numerical, stem: q.stem, subject: q.subject_name,
                                        status: q.status, marks: "1", negative: "" }],
            }))} />
          )}
        </section>
      ))}
      {draft && (
        <div className="sticky-actions">
          <button type="button" className="button secondary" onClick={() => { setSections([...sections, { name: `Section ${sections.length + 1}`, scheme: sections[0]?.scheme ?? "NO_NEGATIVE", rows: [] }]); setDirty(true); }}>Add section</button>
          <button type="button" className="button" disabled={busy || !dirty} onClick={saveSections}>Save questions</button>
          {dirty && <span className="hint">Unsaved changes</span>}
        </div>
      )}
    </>
  );
}

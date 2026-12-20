"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import { ApiError } from "@/lib/auth";
import { catalog, type ExamAdmin, type SubjectAdmin } from "@/lib/questions";
import { adminSeries, type AdminSeries } from "@/lib/series";
import { adminTests, KIND_LABEL, num, type AdminTestSummary, type Pattern, type TestKind } from "@/lib/tests";

const STATUS: Record<string, string> = { draft: "Draft", published: "Published", archived: "Archived" };
const day = (iso: string) => new Date(iso).toLocaleString("en-IN", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });

/** When the test opens and when answers are shown, if either is set. */
function schedule(t: AdminTestSummary) {
  const now = Date.now();
  const parts: string[] = [];
  if (t.release_at) parts.push(`${new Date(t.release_at).getTime() > now ? "Opens" : "Opened"} ${day(t.release_at)}`);
  if (t.answer_key_release_at) parts.push(`answers ${day(t.answer_key_release_at)}`);
  return parts.length ? parts.join(" · ") : "—";
}

export default function AdminTestsPage() {
  const router = useRouter();
  const [items, setItems] = useState<AdminTestSummary[] | null>(null);
  const [exams, setExams] = useState<ExamAdmin[]>([]);
  const [subjects, setSubjects] = useState<SubjectAdmin[]>([]);
  const [patterns, setPatterns] = useState<Pattern[]>([]);
  const [filter, setFilter] = useState({ exam: "", status: "" });
  const [form, setForm] = useState({ exam_code: "", kind: "full_length" as TestKind, pattern_id: "", subject_code: "",
                                     topic_id: "", pyq_year: "", paper: "", question_count: "20", duration_minutes: "", title: "",
                                     whole_bank: true, avoid_series_id: "", mix: "pattern", numerical_percent: "20",
                                     use_weightage: true, levels: "any", easy: "30", medium: "50", hard: "20" });
  const [allSeries, setAllSeries] = useState<AdminSeries[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    adminTests.list(filter).then(setItems).catch((err) => setError(err instanceof ApiError ? err.message : "Could not load."));
  }, [filter]);
  useEffect(() => {
    catalog.exams().then((e) => { setExams(e); setForm((f) => ({ ...f, exam_code: f.exam_code || e[0]?.code || "" })); }).catch(() => {});
    catalog.subjects().then(setSubjects).catch(() => {});
    adminSeries.list().then(setAllSeries).catch(() => {});
  }, []);
  useEffect(() => {
    if (form.exam_code) adminTests.patterns(form.exam_code).then(setPatterns).catch(() => setPatterns([]));
  }, [form.exam_code]);

  const exam = exams.find((e) => e.code === form.exam_code);
  const examSubjects = useMemo(() => subjects.filter((s) => exam?.subjects.some((l) => l.subject_code === s.code)), [subjects, exam]);
  const topics = subjects.find((s) => s.code === form.subject_code)?.topics ?? [];

  async function generate(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    const n = (v: string) => (v ? Number(v) : null);
    try {
      const t = await adminTests.generate({
        exam_code: form.exam_code, kind: form.kind, pattern_id: n(form.pattern_id),
        subject_code: form.kind === "subject_wise" || form.kind === "topic_wise" ? form.subject_code || null : null,
        topic_id: form.kind === "topic_wise" ? n(form.topic_id) : null,
        pyq_year: form.kind === "previous_year" ? n(form.pyq_year) : null,
        paper: form.kind === "previous_year" ? form.paper.trim() || null : null,
        question_count: form.kind === "subject_wise" || form.kind === "topic_wise" ? n(form.question_count) : null,
        duration_minutes: n(form.duration_minutes), title: form.title || null,
        whole_bank: form.whole_bank, avoid_series_id: n(form.avoid_series_id),
        numerical_percent: form.mix === "custom" ? n(form.numerical_percent) : null, use_pattern_mix: form.mix === "pattern",
        use_weightage: form.use_weightage,
        difficulty_mix: form.kind !== "previous_year" && form.levels === "custom"
          ? { easy: Number(form.easy) || 0, medium: Number(form.medium) || 0, hard: Number(form.hard) || 0 } : null,
      });
      sessionStorage.setItem(`test-warnings:${t.id}`, JSON.stringify(t.warnings));
      router.push(`/admin/tests/${t.id}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not build the test.");
      setBusy(false);
    }
  }

  async function empty() {
    setBusy(true);
    setError(null);
    try {
      const t = await adminTests.create({
        title: form.title || `${exam?.short_name ?? form.exam_code} test`, exam_code: form.exam_code, kind: "full_length",
        pattern_id: form.pattern_id ? Number(form.pattern_id) : null, subject_code: null, topic_id: null, pyq_year: null,
        duration_minutes: Number(form.duration_minutes) || patterns[0]?.duration_minutes || 60, instructions: null,
        is_free: false, release_at: null, answer_key_release_at: null,
      });
      router.push(`/admin/tests/${t.id}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not create the test.");
      setBusy(false);
    }
  }

  return (
    <>
      <h1>Mock tests</h1>
      <p className="muted">
        Build a test from published questions (by the exam pattern, a subject, a topic or a previous-year paper), check it,
        then publish. Publishing freezes the questions: later edits in the question bank do not change it.
      </p>

      <form className="card form" onSubmit={generate}>
        <h2>Build a test</h2>
        <div className="grid-3">
          <label>
            Examination
            <select required value={form.exam_code} onChange={(e) => setForm({ ...form, exam_code: e.target.value, pattern_id: "", subject_code: "", topic_id: "" })}>
              {exams.map((x) => <option key={x.code} value={x.code}>{x.short_name}</option>)}
            </select>
          </label>
          <label>
            Type
            <select value={form.kind} onChange={(e) => setForm({ ...form, kind: e.target.value as TestKind })}>
              {Object.entries(KIND_LABEL).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
          </label>
          <label>
            Paper pattern
            <select value={form.pattern_id} onChange={(e) => setForm({ ...form, pattern_id: e.target.value })}>
              <option value="">Latest</option>
              {patterns.map((p) => (
                <option key={p.id} value={p.id}>{p.name} ({p.effective_from_year}){p.is_verified ? "" : " – unverified"}</option>
              ))}
            </select>
          </label>
          {(form.kind === "subject_wise" || form.kind === "topic_wise") && (
            <>
              <label>
                Subject
                <select required value={form.subject_code} onChange={(e) => setForm({ ...form, subject_code: e.target.value, topic_id: "" })}>
                  <option value="">Choose…</option>
                  {examSubjects.map((s) => <option key={s.code} value={s.code}>{s.name}</option>)}
                </select>
              </label>
              {form.kind === "topic_wise" && (
                <label>
                  Topic
                  <select required value={form.topic_id} onChange={(e) => setForm({ ...form, topic_id: e.target.value })}>
                    <option value="">Choose…</option>
                    {topics.map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}
                  </select>
                </label>
              )}
              <label>
                Questions
                <input type="number" min="1" max="500" value={form.question_count} onChange={(e) => setForm({ ...form, question_count: e.target.value })} />
              </label>
            </>
          )}
          {form.kind === "previous_year" && (
            <label>
              Year of the paper
              <input type="number" required min="1980" max="2100" value={form.pyq_year} onChange={(e) => setForm({ ...form, pyq_year: e.target.value })} />
            </label>
          )}
          {form.kind === "previous_year" && (
            <label>
              Paper (optional)
              <input maxLength={120} placeholder="e.g. Agronomy; blank for the exam's main paper" value={form.paper}
                     onChange={(e) => setForm({ ...form, paper: e.target.value })} />
            </label>
          )}
          <label>
            Duration (minutes)
            <input type="number" min="1" max="600" placeholder="From the pattern" value={form.duration_minutes}
              onChange={(e) => setForm({ ...form, duration_minutes: e.target.value })} />
          </label>
          <label>
            Title (optional)
            <input maxLength={300} value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} />
          </label>
          {form.kind !== "previous_year" && (
            <label>
              Theory / numerical mix
              <select value={form.mix} onChange={(e) => setForm({ ...form, mix: e.target.value })}>
                <option value="pattern">As in the exam pattern</option>
                <option value="any">Any mix</option>
                <option value="custom">Set the numerical share…</option>
              </select>
            </label>
          )}
          {form.kind !== "previous_year" && form.mix === "custom" && (
            <label>
              Numerical questions (%)
              <input type="number" min="0" max="100" step="5" value={form.numerical_percent}
                onChange={(e) => setForm({ ...form, numerical_percent: e.target.value })} />
            </label>
          )}
          {form.kind !== "previous_year" && (
            <label>
              Easy / medium / hard
              <select value={form.levels} onChange={(e) => setForm({ ...form, levels: e.target.value })}>
                <option value="any">Any mix</option>
                <option value="custom">Set the shares…</option>
              </select>
            </label>
          )}
          {form.kind !== "previous_year" && form.levels === "custom" && (
            <div className="level-mix">
              {(["easy", "medium", "hard"] as const).map((k) => (
                <label key={k}>
                  {k[0].toUpperCase() + k.slice(1)} (%)
                  <input type="number" min="0" max="100" step="5" value={form[k]}
                    onChange={(e) => setForm({ ...form, [k]: e.target.value })} />
                </label>
              ))}
              <span className={`small ${Number(form.easy) + Number(form.medium) + Number(form.hard) === 100 ? "muted" : "error"}`}>
                Total {Number(form.easy) + Number(form.medium) + Number(form.hard)}% (must be 100). Levels come from
                students&apos; answers once 8 have seen a question; until then, from the writer&apos;s estimate.
              </span>
            </div>
          )}
          {form.kind !== "previous_year" && (
            <label>
              Avoid questions already in
              <select value={form.avoid_series_id} onChange={(e) => setForm({ ...form, avoid_series_id: e.target.value })}>
                <option value="">No series (any question)</option>
                {allSeries.filter((s) => s.exam_code === form.exam_code).map((s) => <option key={s.id} value={s.id}>{s.title}</option>)}
              </select>
            </label>
          )}
        </div>
        {form.kind === "full_length" && (
          <label className="check">
            <input type="checkbox" checked={form.use_weightage} onChange={(e) => setForm({ ...form, use_weightage: e.target.checked })} />
            Follow the subject weightage (e.g. CWC Professional Knowledge: Basic Agriculture 30, Biotechnology 20, Entomology 30, Chemistry 20 questions)
          </label>
        )}
        {form.kind !== "previous_year" && (
          <label className="check">
            <input type="checkbox" checked={form.whole_bank} onChange={(e) => setForm({ ...form, whole_bank: e.target.checked })} />
            Use the whole question bank, matched by syllabus (GATE and state PSC past papers and new questions)
          </label>
        )}
        <div className="actions">
          <button className="button" disabled={busy || !form.exam_code}>{busy ? "Building…" : "Build from the question bank"}</button>
          <button type="button" className="button secondary" disabled={busy || !form.exam_code} onClick={empty}>Empty test (add questions by hand)</button>
        </div>
        <p className="hint">
          {form.whole_bank
            ? "Questions come from every exam's published bank when their topic falls within the chosen exam's syllabus (linked through the syllabus crosswalk), and only in the question types the pattern allows. The draft lists how many came from other exams: check them before publishing."
            : "Only published questions tagged for the chosen exam are used."}{" "}
          Full-length tests follow the pattern's sections; inside a section each subject with a weightage gets its share
          (from the exam's official pattern) and the other subjects share the rest; questions are picked at random and spread over topics.
          Numerical questions are those needing a calculation (all NAT, and MCQs worked out from given data); the rest are theory.
          The pattern's share comes from past papers (GATE AG about 80% numerical in the technical section, BPSC AE about 5%).
        </p>
      </form>

      {error && <p className="error" role="alert">{error}</p>}

      <div className="filters">
        <select aria-label="Examination" value={filter.exam} onChange={(e) => setFilter({ ...filter, exam: e.target.value })}>
          <option value="">All exams</option>
          {exams.map((x) => <option key={x.code} value={x.code}>{x.short_name}</option>)}
        </select>
        <select aria-label="Status" value={filter.status} onChange={(e) => setFilter({ ...filter, status: e.target.value })}>
          <option value="">Any status</option>
          {Object.entries(STATUS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
        </select>
      </div>

      {!items ? <p className="muted">Loading…</p> : items.length === 0 ? <div className="card"><p>No tests yet.</p></div> : (
        <div className="table-wrap">
          <table>
            <thead><tr><th>Test</th><th>Exam</th><th>Type</th><th>Questions</th><th>Time</th><th>Status</th><th>Schedule</th><th>Attempts</th><th></th></tr></thead>
            <tbody>
              {items.map((t) => (
                <tr key={t.id}>
                  <td><Link href={`/admin/tests/${t.id}`}>{t.title}</Link>{t.demo_of_id ? <span className="badge"> Old demo</span> : t.is_free && <span className="badge free"> Free</span>}</td>
                  <td>{t.exam_name}</td>
                  <td>{KIND_LABEL[t.kind]}</td>
                  <td>{t.question_count} · {num(t.total_marks)} marks</td>
                  <td>{t.duration_minutes} min</td>
                  <td><span className={`badge ${t.status}`}>{STATUS[t.status]}</span></td>
                  <td className="small">{schedule(t)}</td>
                  <td>{t.attempt_count}</td>
                  <td className="small">
                    <Link href={`/admin/tests/${t.id}/review`}>Review</Link>
                    {t.status === "published" && <> · <Link href={`/student/tests/${t.slug}`} target="_blank">Open ↗</Link></>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}

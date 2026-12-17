"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useState } from "react";
import { ApiError } from "@/lib/auth";
import {
  catalog, flattenTopics, questions, STATUS_LABEL,
  type ExamAdmin, type QuestionPage, type QuestionStatus, type SubjectAdmin,
} from "@/lib/questions";

const PAGE_SIZE = 25;

/** Question text without Markdown/LaTeX symbols, for the list. */
function plain(text: string) {
  return text.replace(/!\[[^\]]*\]\([^)]*\)/g, "[image]").replace(/[$*_`#>]/g, "").replace(/\s+/g, " ").trim();
}

export default function QuestionListPage() {
  return <Suspense fallback={<p className="muted">Loading…</p>}><QuestionList /></Suspense>;
}

function QuestionList() {
  const initialStatus = useSearchParams().get("status") ?? "";
  const [subjects, setSubjects] = useState<SubjectAdmin[]>([]);
  const [exams, setExams] = useState<ExamAdmin[]>([]);
  const [filters, setFilters] = useState({
    status: initialStatus, type: "", difficulty: "", numerical: "", source: "", subject_id: "", topic_id: "", exam: "", q: "", checked: "",
  });
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const [data, setData] = useState<QuestionPage | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    catalog.subjects().then(setSubjects).catch(() => setSubjects([]));
    catalog.exams().then(setExams).catch(() => setExams([]));
  }, []);

  const load = useCallback(async () => {
    try {
      setData(await questions.list({ ...filters, page, page_size: PAGE_SIZE }));
      setError(null);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load questions.");
    }
  }, [filters, page]);

  useEffect(() => { load(); }, [load]);

  function set(key: keyof typeof filters, value: string) {
    setPage(1);
    setFilters((f) => ({ ...f, [key]: value, ...(key === "subject_id" ? { topic_id: "" } : {}) }));
  }

  const subject = subjects.find((s) => String(s.id) === filters.subject_id);
  const pages = data ? Math.max(1, Math.ceil(data.total / PAGE_SIZE)) : 1;

  return (
    <>
      <div className="row">
        <h1>Question bank</h1>
        <div className="actions">
          <Link href="/admin/questions/check" className="button secondary">✓ Check questions one by one</Link>
          <Link href="/admin/import" className="button secondary">Import CSV/Excel</Link>
          <Link href="/admin/questions/new" className="button">New question</Link>
        </div>
      </div>

      {data && (
        <div className="status-tabs" role="tablist">
          <button className={filters.status === "" ? "active" : ""} onClick={() => set("status", "")}>
            All ({Object.values(data.status_counts).reduce((a, b) => a + b, 0)})
          </button>
          {(Object.keys(STATUS_LABEL) as QuestionStatus[]).map((s) => (
            <button key={s} className={filters.status === s ? "active" : ""} onClick={() => set("status", s)}>
              {STATUS_LABEL[s]} ({data.status_counts[s] ?? 0})
            </button>
          ))}
        </div>
      )}

      <form className="filters" onSubmit={(e) => { e.preventDefault(); set("q", search); }}>
        <input placeholder="Search question text or a code (ICPGAG22-, F1FM-…)" value={search} onChange={(e) => setSearch(e.target.value)} />
        <select value={filters.subject_id} onChange={(e) => set("subject_id", e.target.value)} aria-label="Subject">
          <option value="">All subjects</option>
          {subjects.map((s) => <option key={s.id} value={s.id}>{s.name} ({s.question_count})</option>)}
        </select>
        {subject && (
          <select value={filters.topic_id} onChange={(e) => set("topic_id", e.target.value)} aria-label="Topic">
            <option value="">All topics</option>
            {flattenTopics(subject.topics).map((t) => <option key={t.id} value={t.id}>{t.label}</option>)}
          </select>
        )}
        <select value={filters.exam} onChange={(e) => set("exam", e.target.value)} aria-label="Examination">
          <option value="">All examinations</option>
          {exams.map((x) => <option key={x.code} value={x.code}>{x.short_name}</option>)}
        </select>
        <select value={filters.type} onChange={(e) => set("type", e.target.value)} aria-label="Type">
          <option value="">All types</option>
          <option value="MCQ">MCQ</option><option value="MSQ">MSQ</option><option value="NAT">NAT</option>
        </select>
        <select value={filters.difficulty} onChange={(e) => set("difficulty", e.target.value)} aria-label="Difficulty">
          <option value="">Any difficulty</option>
          <option value="easy">Easy</option><option value="moderate">Moderate</option><option value="difficult">Difficult</option>
        </select>
        <select value={filters.numerical} onChange={(e) => set("numerical", e.target.value)} aria-label="Kind">
          <option value="">Theory and numerical</option>
          <option value="false">Theory only</option><option value="true">Numerical only</option>
        </select>
        <select value={filters.source} onChange={(e) => set("source", e.target.value)} aria-label="Source">
          <option value="">Any source</option>
          <option value="original">Original</option><option value="previous_year">Previous-year</option>
          <option value="ai_generated">AI-generated</option>
        </select>
        <select value={filters.checked} onChange={(e) => set("checked", e.target.value)} aria-label="Checked">
          <option value="">Checked or not</option>
          <option value="true">Checked</option><option value="false">Not checked</option>
        </select>
        <button className="button small">Search</button>
      </form>

      {error && <p className="error" role="alert">{error}</p>}
      {!data ? <p className="muted">Loading…</p> : data.items.length === 0 ? (
        <div className="card">
          <p>No questions match.</p>
          <p className="muted">Add one with <Link href="/admin/questions/new">New question</Link> or import a file.</p>
        </div>
      ) : (
        <>
          <div className="table-wrap">
            <table>
              <thead>
                <tr><th>Question</th><th>Type</th><th>Subject / topic</th><th>Difficulty</th><th>Exams</th><th>Status</th><th>Updated</th></tr>
              </thead>
              <tbody>
                {data.items.map((q) => (
                  <tr key={q.public_id}>
                    <td className="stem-cell">
                      <Link href={`/admin/questions/${q.public_id}`}>
                        {plain(q.stem).slice(0, 160)}{plain(q.stem).length > 160 && "…"}
                      </Link>
                      {q.source === "previous_year" && <span className="badge"> PYQ</span>}
                      {q.source === "ai_generated" && <span className="badge"> AI</span>}
                      <br /><code className="qcode">{q.code}</code>
                    </td>
                    <td>{q.type}<br /><span className="muted small">{q.is_numerical ? "numerical" : "theory"}</span></td>
                    <td>{q.subject_name}{q.topic_name && <><br /><span className="muted">{q.topic_name}</span></>}</td>
                    <td>{q.difficulty}</td>
                    <td>{q.exam_codes.join(", ") || "—"}</td>
                    <td>
                      <span className={`badge ${q.status}`}>{STATUS_LABEL[q.status]}</span>
                      {q.checked_at && <><br /><span className="badge ok" title={`Checked ${new Date(q.checked_at).toLocaleString("en-IN")}`}>✓ checked</span></>}
                    </td>
                    <td>{new Date(q.updated_at).toLocaleDateString("en-IN", { dateStyle: "medium" })}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="pager">
            <button className="button small secondary" disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous</button>
            <span className="muted">Page {page} of {pages} · {data.total} questions · {data.checked} of {data.matching} checked</span>
            <button className="button small secondary" disabled={page >= pages} onClick={() => setPage(page + 1)}>Next</button>
          </div>
        </>
      )}
    </>
  );
}

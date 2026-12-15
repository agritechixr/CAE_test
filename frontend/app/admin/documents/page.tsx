"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError } from "@/lib/auth";
import { documents, fileSize, KIND_LABEL, MAX_DOCUMENT_MB, type DocumentInfo, type DocumentKind } from "@/lib/documents";
import { catalog, type ExamAdmin } from "@/lib/questions";

const BLANK = { title: "", kind: "pyq_paper", exam_code: "", year: "", paper: "", notes: "" };

export default function DocumentsPage() {
  const [items, setItems] = useState<DocumentInfo[] | null>(null);
  const [exams, setExams] = useState<ExamAdmin[]>([]);
  const [filters, setFilters] = useState({ kind: "", exam: "", year: "", q: "" });
  const [form, setForm] = useState(BLANK);
  const [file, setFile] = useState<File | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const load = useCallback(() => {
    documents.list(filters).then(setItems).catch((err) => setError(err instanceof ApiError ? err.message : "Could not load."));
  }, [filters]);

  useEffect(load, [load]);
  useEffect(() => { catalog.exams().then(setExams).catch(() => setExams([])); }, []);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!file) return;
    if (file.size > MAX_DOCUMENT_MB * 1024 * 1024) {
      setError(`Documents must be under ${MAX_DOCUMENT_MB} MB.`);
      return;
    }
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const doc = await documents.upload(file, form);
      setNotice(`Uploaded “${doc.title}”.`);
      setForm(BLANK);
      setFile(null);
      if (fileRef.current) fileRef.current.value = "";
      load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not upload.");
    } finally {
      setBusy(false);
    }
  }

  const examName = (code: string | null) => exams.find((x) => x.code === code)?.short_name ?? code ?? "—";

  return (
    <>
      <h1>Documents</h1>
      <p className="muted">
        Previous-year papers, answer keys and notes. Files are private: only admins can open them, and they are never
        put in the public code repository. A question paper PDF can be turned into draft questions.
      </p>

      <form className="card form" onSubmit={submit}>
        <h2>Upload a document</h2>
        <label>
          File (PDF or Word .docx, up to {MAX_DOCUMENT_MB} MB)
          <input ref={fileRef} type="file" required accept=".pdf,.docx,application/pdf"
            onChange={(e) => { setFile(e.target.files?.[0] ?? null); setError(null); }} />
        </label>
        <div className="grid-3">
          <label>
            Title
            <input maxLength={300} placeholder="Left empty: the file name" value={form.title}
              onChange={(e) => setForm({ ...form, title: e.target.value })} />
          </label>
          <label>
            Kind
            <select value={form.kind} onChange={(e) => setForm({ ...form, kind: e.target.value })}>
              {Object.entries(KIND_LABEL).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
          </label>
          <label>
            Examination
            <select value={form.exam_code} onChange={(e) => setForm({ ...form, exam_code: e.target.value })}>
              <option value="">Not exam-specific</option>
              {exams.map((x) => <option key={x.code} value={x.code}>{x.short_name}</option>)}
            </select>
          </label>
          <label>
            Year
            <input type="number" min="1980" max="2100" value={form.year} onChange={(e) => setForm({ ...form, year: e.target.value })} />
          </label>
          <label>
            Paper / set
            <input maxLength={100} placeholder="e.g. Paper 1, Set A" value={form.paper}
              onChange={(e) => setForm({ ...form, paper: e.target.value })} />
          </label>
        </div>
        <label>
          Notes (optional)
          <input maxLength={5000} value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} />
        </label>
        <div className="actions">
          <button className="button" disabled={!file || busy}>{busy ? "Uploading…" : "Upload"}</button>
        </div>
      </form>

      {error && <p className="error" role="alert">{error}</p>}
      {notice && <p className="hint" role="status">{notice}</p>}

      <form className="filters" onSubmit={(e) => e.preventDefault()}>
        <input placeholder="Search titles" value={filters.q} onChange={(e) => setFilters({ ...filters, q: e.target.value })} />
        <select aria-label="Kind" value={filters.kind} onChange={(e) => setFilters({ ...filters, kind: e.target.value })}>
          <option value="">All kinds</option>
          {Object.entries(KIND_LABEL).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
        </select>
        <select aria-label="Examination" value={filters.exam} onChange={(e) => setFilters({ ...filters, exam: e.target.value })}>
          <option value="">All exams</option>
          {exams.map((x) => <option key={x.code} value={x.code}>{x.short_name}</option>)}
        </select>
        <input type="number" placeholder="Year" aria-label="Year" min="1980" max="2100" value={filters.year}
          onChange={(e) => setFilters({ ...filters, year: e.target.value })} />
      </form>

      {!items ? <p className="muted">Loading…</p> : items.length === 0 ? (
        <div className="card"><p>No documents yet.</p></div>
      ) : (
        <div className="table-wrap">
          <table>
            <thead>
              <tr><th>Title</th><th>Kind</th><th>Exam</th><th>Year</th><th>Size</th><th>Questions</th><th>Uploaded</th></tr>
            </thead>
            <tbody>
              {items.map((d) => (
                <tr key={d.public_id}>
                  <td>
                    <Link href={`/admin/documents/${d.public_id}`}>{d.title}</Link>
                    {d.paper && <span className="muted"> · {d.paper}</span>}
                  </td>
                  <td>{KIND_LABEL[d.kind as DocumentKind]}</td>
                  <td>{examName(d.exam_code)}</td>
                  <td>{d.year ?? "—"}</td>
                  <td>{fileSize(d.size_bytes)}{d.page_count ? `, ${d.page_count} pages` : ""}</td>
                  <td>{d.question_count}</td>
                  <td>{new Date(d.created_at).toLocaleDateString("en-IN", { dateStyle: "medium" })}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}

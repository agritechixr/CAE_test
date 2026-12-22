"use client";

import { useCallback, useEffect, useState, type FormEvent } from "react";
import { ApiError } from "@/lib/auth";
import { adminResearch, citation, type AdminPaper, type AdminPaperPage, type PaperStatus } from "@/lib/research";

const TABS: { status: PaperStatus; label: string }[] = [
  { status: "pending", label: "Waiting for approval" },
  { status: "approved", label: "Shown" },
  { status: "hidden", label: "Hidden" },
];
const when = (iso: string | null) =>
  iso ? new Date(iso).toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short" }) : "never";
const message = (err: unknown, fallback: string) => (err instanceof ApiError ? err.message : fallback);

function PaperRow({ p, topics, onChanged, onError }: {
  p: AdminPaper; topics: string[]; onChanged: () => void; onError: (m: string) => void;
}) {
  const [editing, setEditing] = useState(false);
  const change = (c: Parameters<typeof adminResearch.change>[1]) =>
    adminResearch.change(p.id, c).then(() => { setEditing(false); onChanged(); })
      .catch((err) => onError(message(err, "Could not update the paper.")));

  const save = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    const approve = (e.nativeEvent as SubmitEvent).submitter?.getAttribute("value") === "approve";
    change({ topic: String(f.get("topic")), summary: String(f.get("summary") ?? "").trim() || null,
      featured: f.get("featured") === "on", ...(approve ? { status: "approved" as const } : {}) });
  };

  return (
    <li className="card">
      <div className="message-head">
        <b>{p.featured ? "★ " : ""}{p.title}</b>
        <span className="muted small">{p.topic}</span>
      </div>
      <div className="small">
        <a href={p.url} target="_blank" rel="noopener noreferrer nofollow">Open the paper ↗</a>
        <span className="muted"> · {citation(p)} · {p.source} · found {when(p.found_at)}</span>
      </div>
      {p.summary && !editing && <p className="small">{p.summary}</p>}
      {editing ? (
        <form className="notice-edit" onSubmit={save}>
          <label>Topic
            <select name="topic" defaultValue={p.topic}>{topics.map((t) => <option key={t} value={t}>{t}</option>)}</select>
          </label>
          <label>Why it matters (our own words, one or two lines)
            <textarea name="summary" rows={2} maxLength={600} defaultValue={p.summary ?? ""} />
          </label>
          <label className="small"><input type="checkbox" name="featured" defaultChecked={p.featured} /> Show on the home page</label>
          <div className="actions">
            {p.status !== "approved" && <button className="button small" name="do" value="approve">✓ Save and approve</button>}
            <button className="button secondary small" name="do" value="save">Save</button>
            <button type="button" className="button secondary small" onClick={() => setEditing(false)}>Cancel</button>
          </div>
        </form>
      ) : (
        <div className="actions">
          {p.status !== "approved" && <button type="button" className="button small" onClick={() => setEditing(true)}>✓ Approve (add a note)</button>}
          {p.status !== "approved" && <button type="button" className="button secondary small" onClick={() => change({ status: "approved" })}>Approve as it is</button>}
          {p.status !== "hidden" && <button type="button" className="button secondary small" onClick={() => change({ status: "hidden" })}>Hide</button>}
          {p.status === "hidden" && <button type="button" className="button secondary small" onClick={() => change({ status: "pending" })}>Move back to waiting</button>}
          {p.status === "approved" && (
            <button type="button" className="button secondary small" onClick={() => change({ featured: !p.featured })}>
              {p.featured ? "Remove from home page" : "★ Show on home page"}
            </button>
          )}
          <button type="button" className="button secondary small" onClick={() => setEditing(true)}>Edit</button>
        </div>
      )}
    </li>
  );
}

function AddForm({ topics, onAdded, onError }: { topics: string[]; onAdded: () => void; onError: (m: string) => void }) {
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const submit = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const form = e.currentTarget;
    const f = new FormData(form);
    const text = (k: string) => String(f.get(k) ?? "").trim();
    setBusy(true);
    adminResearch.add({ title: text("title"), authors: text("authors"), venue: text("venue") || null, year: Number(text("year")),
      url: text("url"), topic: text("topic"), summary: text("summary") || null, featured: f.get("featured") === "on" })
      .then(() => { form.reset(); setOpen(false); onAdded(); })
      .catch((err) => onError(message(err, "Could not add the paper.")))
      .finally(() => setBusy(false));
  };
  if (!open) return <button type="button" className="button secondary" onClick={() => setOpen(true)}>+ Add a paper by hand</button>;
  return (
    <form className="card notice-edit" onSubmit={submit}>
      <p className="muted small">For journal papers (ICAR, Elsevier, Springer, Nature) and Indian research the arXiv search does not find. Shown at once.</p>
      <label>Title<input name="title" required minLength={5} maxLength={500} /></label>
      <label>Authors<input name="authors" required maxLength={500} placeholder="A. Kumar, B. Singh et al." /></label>
      <label>Journal or conference<input name="venue" maxLength={300} /></label>
      <label>Year<input name="year" type="number" min={1900} max={2100} required /></label>
      <label>Link (DOI or paper page)<input name="url" type="url" required placeholder="https://" /></label>
      <label>Topic<select name="topic">{topics.map((t) => <option key={t} value={t}>{t}</option>)}</select></label>
      <label>Why it matters (our own words)<textarea name="summary" rows={2} maxLength={600} /></label>
      <label className="small"><input type="checkbox" name="featured" /> Show on the home page</label>
      <div className="actions">
        <button className="button" disabled={busy}>{busy ? "Adding…" : "Add and show"}</button>
        <button type="button" className="button secondary" onClick={() => setOpen(false)}>Cancel</button>
      </div>
    </form>
  );
}

export default function AdminResearchPage() {
  const [status, setStatus] = useState<PaperStatus>("pending");
  const [page, setPage] = useState(1);
  const [data, setData] = useState<AdminPaperPage | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(() => {
    adminResearch.list(status, page).then((d) => { setData(d); setError(null); })
      .catch((err) => setError(message(err, "Could not load the papers.")));
  }, [status, page]);
  useEffect(load, [load]);

  const searchNow = () => {
    setBusy(true);
    adminResearch.searchNow().then(load).catch((err) => setError(message(err, "Could not search arXiv.")))
      .finally(() => setBusy(false));
  };
  const pages = data ? Math.max(1, Math.ceil(data.total / 50)) : 1;
  const topics = data?.topics ?? [];
  return (
    <>
      <h1>Research papers</h1>
      <p className="muted">Every 14 days the site searches arXiv for new agriculture papers in AI, computer vision and
        robotics and keeps them here (“Search arXiv now” searches at once). Nothing is shown until you approve it. Papers marked ★ appear in “Research and
        development” on the home page (featured first, then the newest).</p>
      {data && (
        <div className="card">
          <h3>Search</h3>
          <ul className="plain-list small">
            {data.sources.map((s) => (
              <li key={s.code}><b>{s.name}</b> · last search {when(s.last_run_at)} · {s.last_found} papers, {s.last_new} new
                {s.warning && <div className="error">⚠ {s.warning}</div>}</li>
            ))}
          </ul>
          <div className="actions">
            <button type="button" className="button secondary small" disabled={busy} onClick={searchNow}>{busy ? "Searching…" : "Search arXiv now"}</button>
          </div>
        </div>
      )}
      <AddForm topics={topics} onAdded={() => { setStatus("approved"); setPage(1); load(); }} onError={setError} />
      <div className="filters">
        {TABS.map((t) => (
          <button key={t.status} type="button" className={`chip${status === t.status ? " active" : ""}`}
            onClick={() => { setStatus(t.status); setPage(1); }}>
            {t.label}{data ? <span className="chip-count">{data.counts[t.status] ?? 0}</span> : null}
          </button>
        ))}
      </div>
      {error && <p className="error">{error}</p>}
      {!data ? <p className="muted">Loading…</p> : data.items.length === 0 ? <p className="muted">Nothing here.</p> : (
        <ul className="message-list">
          {data.items.map((p) => <PaperRow key={`${p.id}-${p.status}-${p.featured}-${p.topic}-${p.summary ?? ""}`} p={p} topics={topics} onChanged={load} onError={setError} />)}
        </ul>
      )}
      {pages > 1 && (
        <div className="actions">
          <button className="button secondary small" disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous</button>
          <span className="muted small">Page {page} of {pages}</span>
          <button className="button secondary small" disabled={page >= pages} onClick={() => setPage(page + 1)}>Next</button>
        </div>
      )}
    </>
  );
}

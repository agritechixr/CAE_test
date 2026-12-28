"use client";

import { useCallback, useEffect, useState, type FormEvent } from "react";
import { ApiError } from "@/lib/auth";
import { adminNews, type AdminNews, type AdminNewsPage, type NewsStatus } from "@/lib/news";

const TABS: { status: NewsStatus; label: string }[] = [
  { status: "pending", label: "Waiting for approval" },
  { status: "approved", label: "On Current affairs" },
  { status: "hidden", label: "Hidden" },
];
const when = (iso: string | null) =>
  iso ? new Date(iso).toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short" }) : "never";
const message = (err: unknown, fallback: string) => (err instanceof ApiError ? err.message : fallback);

function Fields({ categories, item }: { categories: string[]; item?: AdminNews }) {
  return (
    <>
      <label>Summary in our own words (one or two lines; shown to students)
        <textarea name="summary" rows={2} maxLength={600} defaultValue={item?.summary ?? ""}
          placeholder="What happened, with the facts an exam may ask: name, place, number, date." />
      </label>
      <label>Category
        <select name="category" defaultValue={item?.category ?? ""}>
          <option value="">None</option>
          {categories.map((c) => <option key={c} value={c}>{c}</option>)}
        </select>
      </label>
      <label>Date of the news<input name="news_date" type="date" defaultValue={item?.news_date ?? ""} /></label>
    </>
  );
}

function NewsRow({ n, categories, onChanged, onError }: {
  n: AdminNews; categories: string[]; onChanged: () => void; onError: (m: string) => void;
}) {
  const [editing, setEditing] = useState(false);

  const change = (c: Parameters<typeof adminNews.change>[1]) =>
    adminNews.change(n.id, c).then(() => { setEditing(false); onChanged(); })
      .catch((err) => onError(message(err, "Could not update the item.")));

  const save = (e: FormEvent<HTMLFormElement>, approve: boolean) => {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    const text = (k: string) => String(f.get(k) ?? "").trim();
    change({
      title: text("title") || n.title, summary: text("summary") || null, category: text("category") || null,
      ...(text("news_date") ? { news_date: text("news_date") } : {}), ...(approve ? { status: "approved" as const } : {}),
    });
  };

  return (
    <li className="card">
      <div className="message-head">
        <b>{n.title}</b>
        <span className="muted small">{n.news_date}</span>
      </div>
      <div className="small">
        <a href={n.url} target="_blank" rel="noopener noreferrer nofollow">Open the article ↗</a>
        <span className="muted"> · {n.source_name}{n.category ? ` · ${n.category}` : ""} · found {when(n.found_at)}</span>
      </div>
      {n.summary && !editing && <p className="small">{n.summary}</p>}
      {editing ? (
        <form className="notice-edit" onSubmit={(e) => save(e, (e.nativeEvent as SubmitEvent).submitter?.getAttribute("value") === "approve")}>
          <label>Headline<input name="title" defaultValue={n.title} maxLength={500} /></label>
          <Fields categories={categories} item={n} />
          <div className="actions">
            {n.status !== "approved" && <button className="button small" name="do" value="approve">✓ Save and approve</button>}
            <button className="button secondary small" name="do" value="save">Save</button>
            <button type="button" className="button secondary small" onClick={() => setEditing(false)}>Cancel</button>
          </div>
        </form>
      ) : (
        <div className="actions">
          {n.status !== "approved" && (
            <button type="button" className="button small" onClick={() => setEditing(true)}>✓ Approve (add a summary)</button>
          )}
          {n.status !== "approved" && (
            <button type="button" className="button secondary small" onClick={() => change({ status: "approved" })}>Approve as it is</button>
          )}
          {n.status !== "hidden" && (
            <button type="button" className="button secondary small" onClick={() => change({ status: "hidden" })}>Hide</button>
          )}
          {n.status === "hidden" && (
            <button type="button" className="button secondary small" onClick={() => change({ status: "pending" })}>Move back to waiting</button>
          )}
          {n.status === "approved" && (
            <button type="button" className="button secondary small" onClick={() => setEditing(true)}>Edit</button>
          )}
        </div>
      )}
    </li>
  );
}

function AddForm({ categories, onAdded, onError }: { categories: string[]; onAdded: () => void; onError: (m: string) => void }) {
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);

  const submit = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const form = e.currentTarget;
    const f = new FormData(form);
    const text = (k: string) => String(f.get(k) ?? "").trim() || null;
    setBusy(true);
    adminNews.add({ title: text("title") ?? "", url: text("url") ?? "", summary: text("summary"),
      category: text("category"), news_date: text("news_date") })
      .then(() => { form.reset(); setOpen(false); onAdded(); })
      .catch((err) => onError(message(err, "Could not add the item.")))
      .finally(() => setBusy(false));
  };

  if (!open) return <button type="button" className="button secondary" onClick={() => setOpen(true)}>+ Add news by hand</button>;
  return (
    <form className="card notice-edit" onSubmit={submit}>
      <p className="muted small">For PIB releases (Ministry of Agriculture), the Department of Agriculture, newspapers and
        anything the daily reader cannot read. It is shown at once.{" "}
        <a href="https://www.pib.gov.in/allRel.aspx" target="_blank" rel="noopener noreferrer">Open PIB releases</a>, choose
        the Ministry of Agriculture, then copy the headline and link here.</p>
      <label>Headline<input name="title" required minLength={5} maxLength={500} /></label>
      <label>Link<input name="url" type="url" required placeholder="https://" /></label>
      <Fields categories={categories} />
      <div className="actions">
        <button className="button" disabled={busy}>{busy ? "Adding…" : "Add and show"}</button>
        <button type="button" className="button secondary" onClick={() => setOpen(false)}>Cancel</button>
      </div>
    </form>
  );
}

export default function AdminCurrentAffairsPage() {
  const [status, setStatus] = useState<NewsStatus>("pending");
  const [page, setPage] = useState(1);
  const [data, setData] = useState<AdminNewsPage | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [reading, setReading] = useState(false);

  const load = useCallback(() => {
    adminNews.list(status, page).then((d) => { setData(d); setError(null); })
      .catch((err) => setError(message(err, "Could not load the news.")));
  }, [status, page]);
  useEffect(load, [load]);

  const readNow = () => {
    setReading(true);
    adminNews.readNow().then(load).catch((err) => setError(message(err, "Could not read the websites.")))
      .finally(() => setReading(false));
  };

  const pages = data ? Math.max(1, Math.ceil(data.total / 50)) : 1;
  const categories = data?.categories ?? [];
  return (
    <>
      <h1>Current affairs</h1>
      <p className="muted">Every morning at 7:30 the site reads the websites below and keeps new headlines here. Nothing is shown to students until you approve it. Add a one-line summary in your own
        words: students see the headline, your summary and a link to the article, never the article itself.</p>

      {data && (
        <div className="card">
          <h3>Websites read</h3>
          <ul className="plain-list small">
            {data.sources.map((s) => (
              <li key={s.code}>
                <b>{s.name}</b> · last read {when(s.last_run_at)} · {s.last_found} headlines, {s.last_new} new
                {s.warning && <div className="error">⚠ {s.warning}</div>}
              </li>
            ))}
          </ul>
          <div className="actions">
            <button type="button" className="button secondary small" disabled={reading} onClick={readNow}>
              {reading ? "Reading…" : "Read the websites now"}
            </button>
          </div>
        </div>
      )}

      <AddForm categories={categories} onAdded={() => { setStatus("approved"); setPage(1); load(); }} onError={setError} />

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
          {data.items.map((n) => (
            <NewsRow key={`${n.id}-${n.status}-${n.summary ?? ""}`} n={n} categories={categories} onChanged={load} onError={setError} />
          ))}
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

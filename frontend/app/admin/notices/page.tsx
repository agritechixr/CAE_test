"use client";

import { useCallback, useEffect, useState, type FormEvent } from "react";
import { ApiError } from "@/lib/auth";
import {
  adminNotices, EXAM_LABELS, type AdminNotice, type NoticePage, type NoticeStatus,
} from "@/lib/notices";

const TABS: { status: NoticeStatus; label: string }[] = [
  { status: "pending", label: "Waiting for approval" },
  { status: "approved", label: "Shown" },
  { status: "hidden", label: "Hidden" },
];
const EXAMS = Object.entries(EXAM_LABELS);
const when = (iso: string | null) =>
  iso ? new Date(iso).toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short" }) : "never";
const message = (err: unknown, fallback: string) => (err instanceof ApiError ? err.message : fallback);

function NoticeRow({ n, telegram, onChanged, onError, onShared }: {
  n: AdminNotice; telegram: boolean; onChanged: () => void; onError: (m: string) => void; onShared: (m: string) => void;
}) {
  const [sharing, setSharing] = useState(false);
  const [editing, setEditing] = useState(false);
  const [title, setTitle] = useState(n.title);
  const [exam, setExam] = useState(n.exam_code ?? "");
  const [until, setUntil] = useState(n.show_until ?? "");

  const change = (c: Parameters<typeof adminNotices.change>[1]) =>
    adminNotices.change(n.id, c).then(() => { setEditing(false); onChanged(); })
      .catch((err) => onError(message(err, "Could not update the notification.")));

  const share = () => {
    const also = n.status === "pending" ? " It will also be approved and shown on the website." : "";
    if (!window.confirm(`Send this to the Telegram channel and groups now?${also}\n\n${n.title}`)) return;
    setSharing(true);
    adminNotices.share(n.id)
      .then((r) => {
        onShared(r.sent === r.chats ? `Shared on Telegram: ${n.title}`
          : `Shared in ${r.sent} of ${r.chats} Telegram chats (the others did not accept it): ${n.title}`);
        onChanged();
      })
      .catch((err) => onError(message(err, "Could not share it on Telegram.")))
      .finally(() => setSharing(false));
  };

  return (
    <li className="card">
      <div className="message-head">
        <b>{n.title}</b>
        <span className="muted small">{n.published_on ?? "no date"}</span>
      </div>
      <div className="small">
        <a href={n.url} target="_blank" rel="noopener noreferrer nofollow">Open the official page ↗</a>
        <span className="muted"> · from {n.source}{n.exam_code ? ` · ${EXAM_LABELS[n.exam_code] ?? n.exam_code}` : ""}
          {n.show_until ? ` · shown until ${n.show_until}` : ""} · found {when(n.found_at)}
          {n.telegram_at ? ` · ✓ on Telegram ${when(n.telegram_at)}` : ""}</span>
        {!n.relevant && <span className="muted"> · may not be about Agricultural Engineering</span>}
      </div>
      {editing ? (
        <div className="notice-edit">
          <label>Title<input value={title} onChange={(e) => setTitle(e.target.value)} maxLength={500} /></label>
          <label>Exam
            <select value={exam} onChange={(e) => setExam(e.target.value)}>
              <option value="">None</option>
              {EXAMS.map(([code, label]) => <option key={code} value={code}>{label}</option>)}
            </select>
          </label>
          <label>Show until (optional)<input type="date" value={until} onChange={(e) => setUntil(e.target.value)} /></label>
          <div className="actions">
            <button type="button" className="button small"
              onClick={() => change({ title, exam_code: exam || null, show_until: until || null })}>Save</button>
            <button type="button" className="button secondary small" onClick={() => setEditing(false)}>Cancel</button>
          </div>
        </div>
      ) : (
        <div className="actions">
          {n.status !== "approved" && (
            <button type="button" className="button small" onClick={() => change({ status: "approved" })}>
              ✓ Approve (show it)
            </button>
          )}
          {n.status !== "hidden" && (
            <button type="button" className="button secondary small" onClick={() => change({ status: "hidden" })}>Hide</button>
          )}
          {n.status === "hidden" && (
            <button type="button" className="button secondary small" onClick={() => change({ status: "pending" })}>
              Move back to waiting
            </button>
          )}
          <button type="button" className="button secondary small" onClick={() => setEditing(true)}>Edit</button>
          {telegram && n.status !== "hidden" && !n.telegram_at && (
            <button type="button" className="button secondary small" disabled={sharing} onClick={share}>
              {sharing ? "Sharing…" : n.status === "pending" ? "Approve and share on Telegram" : "Share on Telegram"}
            </button>
          )}
        </div>
      )}
    </li>
  );
}

function AddForm({ onAdded, onError }: { onAdded: () => void; onError: (m: string) => void }) {
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);

  const submit = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const form = e.currentTarget;
    const f = new FormData(form);
    const text = (k: string) => String(f.get(k) ?? "").trim() || null;
    setBusy(true);
    adminNotices.add({
      title: text("title") ?? "", url: text("url") ?? "", exam_code: text("exam_code"),
      published_on: text("published_on"), show_until: text("show_until"),
    }).then(() => { form.reset(); setOpen(false); onAdded(); })
      .catch((err) => onError(message(err, "Could not add the notification.")))
      .finally(() => setBusy(false));
  };

  if (!open) {
    return <button type="button" className="button secondary" onClick={() => setOpen(true)}>+ Add a notification by hand</button>;
  }
  return (
    <form className="card notice-edit" onSubmit={submit}>
      <p className="muted small">For the websites the daily reader cannot read (listed above). It is shown
        at once on the Notifications page; the home page shows the first three.</p>
      <label>Title<input name="title" required minLength={5} maxLength={500} /></label>
      <label>Link to the official page<input name="url" type="url" required placeholder="https://" /></label>
      <label>Exam
        <select name="exam_code" defaultValue="">
          <option value="">None</option>
          {EXAMS.map(([code, label]) => <option key={code} value={code}>{label}</option>)}
        </select>
      </label>
      <label>Date of the notice<input name="published_on" type="date" /></label>
      <label>Show until (optional)<input name="show_until" type="date" /></label>
      <div className="actions">
        <button className="button" disabled={busy}>{busy ? "Adding…" : "Add and show"}</button>
        <button type="button" className="button secondary" onClick={() => setOpen(false)}>Cancel</button>
      </div>
    </form>
  );
}

export default function NoticesPage() {
  const [status, setStatus] = useState<NoticeStatus>("pending");
  const [relevantOnly, setRelevantOnly] = useState(false);
  const [page, setPage] = useState(1);
  const [data, setData] = useState<NoticePage | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [reading, setReading] = useState(false);
  const [shared, setShared] = useState<string | null>(null);

  const load = useCallback(() => {
    adminNotices.list(status, relevantOnly, page).then((d) => { setData(d); setError(null); })
      .catch((err) => setError(message(err, "Could not load the notifications.")));
  }, [status, relevantOnly, page]);
  useEffect(load, [load]);

  const readNow = () => {
    setReading(true);
    adminNotices.readNow().then(load)
      .catch((err) => setError(message(err, "Could not read the websites.")))
      .finally(() => setReading(false));
  };

  const pages = data ? Math.max(1, Math.ceil(data.total / 50)) : 1;
  return (
    <>
      <h1>Exam notifications</h1>
      <p className="muted">Every morning at 7:30 the site reads the official websites below and keeps new notices here: exams,
        state commissions, agricultural universities and the project posts of ICAR institutes. Notices older than one month are
        left out; “no date” means the website does not tell the date. Nothing is shown to visitors until you approve it. Open the official page before approving.
        Approved ones also go to Telegram: notices of an exam on this site the next morning, all others together on Sunday
        at 8:00. Press “Share on Telegram” to send one at once; it is not sent again later.</p>

      {data && (
        <div className="card">
          <h3>Websites read</h3>
          <p className="muted small">{data.sources.length} websites. Open a group to see each one.</p>
          {[...new Set(data.sources.map((s) => s.group))].map((group) => {
            const inside = data.sources.filter((s) => s.group === group);
            const fresh = inside.reduce((n, s) => n + s.last_new, 0), faults = inside.filter((s) => s.warning).length;
            return (
              <details key={group}>
                <summary>
                  <b>{group}</b> ({inside.length}) · {fresh} new at the last read
                  {faults > 0 && <span className="error"> · ⚠ {faults} not read</span>}
                </summary>
                <ul className="plain-list small">
                  {inside.map((s) => (
                    <li key={s.code}>
                      <a href={s.url} target="_blank" rel="noopener noreferrer nofollow"><b>{s.name}</b></a>
                      {" "}· last read {when(s.last_run_at)} · {s.last_found} links, {s.last_new} new
                      {s.warning && <div className="error">⚠ {s.warning}</div>}
                    </li>
                  ))}
                </ul>
              </details>
            );
          })}
          <details>
            <summary><b>Open these yourself</b> ({data.by_hand.length}): the site cannot read them</summary>
            <ul className="plain-list small">
              {data.by_hand.map((s) => (
                <li key={s.url}><a href={s.url} target="_blank" rel="noopener noreferrer nofollow">{s.name}</a></li>
              ))}
            </ul>
          </details>
          <div className="actions">
            <button type="button" className="button secondary small" disabled={reading} onClick={readNow}>
              {reading ? "Reading…" : "Read the websites now"}
            </button>
          </div>
        </div>
      )}

      <AddForm onAdded={() => { setStatus("approved"); setPage(1); load(); }} onError={setError} />

      <div className="filters">
        {TABS.map((t) => (
          <button key={t.status} type="button" className={`chip${status === t.status ? " active" : ""}`}
            onClick={() => { setStatus(t.status); setPage(1); }}>
            {t.label}{data ? <span className="chip-count">{data.counts[t.status] ?? 0}</span> : null}
          </button>
        ))}
        <label className="small">
          <input type="checkbox" checked={relevantOnly} onChange={(e) => { setRelevantOnly(e.target.checked); setPage(1); }} />
          {" "}Only ones about agriculture
        </label>
      </div>
      {error && <p className="error">{error}</p>}
      {shared && <p className="ok-text" role="status">{shared}</p>}
      {!data ? <p className="muted">Loading…</p> : data.items.length === 0 ? (
        <p className="muted">No notifications here.</p>
      ) : (
        <ul className="message-list">
          {data.items.map((n) => <NoticeRow key={`${n.id}-${n.status}`} n={n} telegram={data.telegram} onChanged={load}
            onError={(m) => { setShared(null); setError(m); }} onShared={setShared} />)}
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

"use client";

import { useCallback, useEffect, useState } from "react";
import ReadyMessage from "@/components/ReadyMessage";
import { ApiError } from "@/lib/auth";
import { adminMessages, type MessagePage } from "@/lib/messages";

const TABS: { handled: boolean | null; label: string }[] = [
  { handled: false, label: "New" }, { handled: true, label: "Done" }, { handled: null, label: "All" },
];

export default function MessagesPage() {
  const [handled, setHandled] = useState<boolean | null>(false);
  const [page, setPage] = useState(1);
  const [data, setData] = useState<MessagePage | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    adminMessages.list(handled, page).then(setData)
      .catch((err) => setError(err instanceof ApiError ? err.message : "Could not load the messages."));
  }, [handled, page]);
  useEffect(load, [load]);

  const mark = (id: number, value: boolean) =>
    adminMessages.mark(id, value).then(load)
      .catch((err) => setError(err instanceof ApiError ? err.message : "Could not update the message."));

  const pages = data ? Math.max(1, Math.ceil(data.total / 50)) : 1;
  return (
    <>
      <h1>Messages</h1>
      <p className="muted">Sent by visitors through the contact form at the bottom of every page. Each one is also
        emailed to the site inbox; reply by email or phone, then mark it done.</p>
      <div className="filters">
        {TABS.map((t) => (
          <button key={t.label} type="button" className={`chip${handled === t.handled ? " active" : ""}`}
            onClick={() => { setHandled(t.handled); setPage(1); }}>
            {t.label}{t.handled === false && data ? <span className="chip-count">{data.open}</span> : null}
          </button>
        ))}
      </div>
      {error && <p className="error">{error}</p>}
      {!data ? <p className="muted">Loading…</p> : data.items.length === 0 ? (
        <p className="muted">No messages here.</p>
      ) : (
        <ul className="message-list">
          {data.items.map((m) => (
            <li key={m.id} className="card">
              <div className="message-head">
                <b>{m.name}</b>
                <span className="muted small">{new Date(m.created_at).toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short" })}</span>
              </div>
              <div className="small">
                <a href={`tel:+91${m.phone}`}>{m.phone}</a> · <ReadyMessage to={{ name: m.name, email: m.email, phone: m.phone, message: m.message, email_verified: true }} label={m.email} className="link" />
                {m.page ? <span className="muted"> · from {m.page}</span> : null}
              </div>
              <p className="message-body">{m.message}</p>
              <button type="button" className="button secondary small" onClick={() => mark(m.id, !m.handled)}>
                {m.handled ? "Mark as new" : "Mark as done"}
              </button>
            </li>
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

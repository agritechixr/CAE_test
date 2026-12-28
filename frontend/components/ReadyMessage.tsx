"use client";

import { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { gmailUrl, mailtoUrl, repliesFor, unfilled, whatsappUrl, type Recipient } from "@/lib/replies";

/** A button or link that opens the ready messages for one person: choose, change, then send. Nothing is sent by the site. */
export default function ReadyMessage({ to, label = "Email", className = "button secondary small" }: {
  to: Recipient; label?: string; className?: string;
}) {
  const [open, setOpen] = useState(false);
  return (
    <>
      <button type="button" className={className} onClick={() => setOpen(true)} title="Choose a ready message">{label}</button>
      {open && createPortal(<Dialog to={to} onClose={() => setOpen(false)} />, document.body)}
    </>
  );
}

function Dialog({ to, onClose }: { to: Recipient; onClose: () => void }) {
  const [replies] = useState(() => repliesFor(to));
  const [key, setKey] = useState(replies[0].key);
  const [subject, setSubject] = useState(replies[0].subject);
  const [body, setBody] = useState(replies[0].body);
  const [copied, setCopied] = useState<string | null>(null);
  const select = useRef<HTMLSelectElement>(null);

  useEffect(() => {
    const before = document.activeElement as HTMLElement | null;
    select.current?.focus();
    const close = (e: KeyboardEvent) => { if (e.key === "Escape") onClose(); };
    document.addEventListener("keydown", close);
    return () => { document.removeEventListener("keydown", close); before?.focus(); };
  }, [onClose]);

  const choose = (k: string) => {
    const r = replies.find((x) => x.key === k) ?? replies[0];
    setKey(r.key); setSubject(r.subject); setBody(r.body); setCopied(null);
  };
  const copy = () => navigator.clipboard.writeText(body)
    .then(() => setCopied("Copied ✓")).catch(() => setCopied("Could not copy: select the text instead"));

  const suggested = replies.filter((r) => r.suggested);
  const others = replies.filter((r) => !r.suggested);
  const fill = unfilled(body);
  const options = (list: typeof replies) => list.map((r) => <option key={r.key} value={r.key}>{r.label}</option>);
  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="ready-title"
      onMouseDown={(e) => { if (e.target === e.currentTarget) onClose(); }}>
      <div className="modal ready-message">
        <h2 id="ready-title">Message to {to.name}</h2>
        <p className="muted small">{to.email}{to.phone ? ` · ${to.phone}` : ""}</p>
        {to.message && <p className="ready-quote small">{to.message}</p>}
        <label>Ready message
          <select ref={select} value={key} onChange={(e) => choose(e.target.value)}>
            {suggested.length > 0 && <optgroup label="Best for this student">{options(suggested)}</optgroup>}
            <optgroup label={suggested.length ? "Other messages" : "Messages"}>{options(others)}</optgroup>
          </select>
        </label>
        <label>Subject <input value={subject} onChange={(e) => setSubject(e.target.value)} /></label>
        <label>Message <textarea rows={11} value={body} onChange={(e) => setBody(e.target.value)} /></label>
        {fill && <p className="error small">Write your own words in place of the [ ] part, then send.</p>}
        {key === "verify" && to.phone && (
          <p className="notice small">If the email address has a spelling mistake, an email will not reach them. WhatsApp is safer here.</p>
        )}
        <div className="actions">
          {!fill && <>
            <a className="button small" href={gmailUrl(to.email, subject, body)} target="_blank" rel="noopener noreferrer">Open in Gmail</a>
            <a className="button secondary small" href={mailtoUrl(to.email, subject, body)}>Open in Mail app</a>
            {to.phone && <a className="button secondary small" href={whatsappUrl(to.phone, body)} target="_blank" rel="noopener noreferrer">WhatsApp</a>}
          </>}
          <button type="button" className="button secondary small" onClick={copy}>Copy text</button>
          <button type="button" className="link" onClick={onClose}>Close</button>
        </div>
        <p className="muted small" role="status">{copied ?? "Nothing is sent until you press Send there. Check the From address first."}</p>
      </div>
    </div>
  );
}

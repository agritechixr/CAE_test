"use client";

import { usePathname } from "next/navigation";
import { useState } from "react";
import { ApiError, call } from "@/lib/auth";

type Fields = { name: string; phone: string; email: string; message: string };
const EMPTY: Fields = { name: "", phone: "", email: "", message: "" };

/** "Send us a message": name, mobile number, email and message, all required. */
export default function ContactForm({ dark = false }: { dark?: boolean }) {
  const page = usePathname();
  const [f, setF] = useState<Fields>(EMPTY);
  const [website, setWebsite] = useState(""); // hidden trap for bots
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<string | null>(null);
  const set = (k: keyof Fields) => (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) =>
    setF({ ...f, [k]: e.target.value });

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      const r = await call<{ message: string }>("/contact", {
        method: "POST", body: JSON.stringify({ ...f, page, website }),
      });
      setDone(r.message);
      setF(EMPTY);
    } catch (err) {
      setError(err instanceof ApiError
        ? (err.status === 429 ? "Too many messages from your connection. Please try again later." : err.message)
        : "Could not send your message. Please check your internet and try again.");
    } finally {
      setBusy(false);
    }
  }

  if (done) {
    return (
      <div className={`contact-form${dark ? " dark" : ""}`}>
        <p className="contact-done" role="status">✓ {done}</p>
        <button type="button" className="button secondary small" onClick={() => setDone(null)}>Send another message</button>
      </div>
    );
  }
  return (
    <form className={`form compact contact-form${dark ? " dark" : ""}`} onSubmit={submit}>
      <div className="contact-row">
        <label>Name *
          <input required minLength={2} maxLength={100} autoComplete="name" value={f.name} onChange={set("name")} />
        </label>
        <label>Mobile number *
          <input required type="tel" inputMode="tel" maxLength={20} autoComplete="tel" pattern="[\d\s+()\-]{10,20}"
                 title="10-digit mobile number" value={f.phone} onChange={set("phone")} />
        </label>
        <label>Email *
          <input required type="email" maxLength={254} autoComplete="email" value={f.email} onChange={set("email")} />
        </label>
      </div>
      <label>Message *
        <textarea required minLength={5} maxLength={4000} rows={3} value={f.message} onChange={set("message")} />
      </label>
      <label className="contact-trap" aria-hidden="true">Website
        <input tabIndex={-1} autoComplete="off" value={website} onChange={(e) => setWebsite(e.target.value)} />
      </label>
      {error && <p className="error" role="alert">{error}</p>}
      <div>
        <button className="button" type="submit" disabled={busy}>{busy ? "Sending…" : "Send message"}</button>
      </div>
    </form>
  );
}

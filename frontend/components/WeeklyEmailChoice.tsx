"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ApiError, call } from "@/lib/auth";

type State = { weekly: boolean; first_name: string };

export default function WeeklyEmailChoice({ u, t }: { u: string; t: string }) {
  const [state, setState] = useState<State | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [changed, setChanged] = useState(false);
  const q = `?u=${encodeURIComponent(u)}&t=${encodeURIComponent(t)}`;

  useEffect(() => {
    if (!u || !t) {
      setError("This link is not complete. Open it again from the email.");
      return;
    }
    call<State>(`/email/weekly${q}`).then(setState)
      .catch((e) => setError(e instanceof ApiError ? e.message : "Something went wrong. Please try again."));
  }, [u, t, q]);

  async function choose(on: boolean) {
    setBusy(true);
    setError(null);
    try {
      setState(await call<State>(`/email/${on ? "subscribe" : "unsubscribe"}${q}`, { method: "POST" }));
      setChanged(true);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Something went wrong. Please try again.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="auth-card">
      <h1>Weekly email</h1>
      {error && <p className="error" role="alert">{error}</p>}
      {!state && !error && <p className="muted">Loading…</p>}
      {state && (
        <>
          <p>
            {state.first_name ? `${state.first_name}, ` : ""}
            {state.weekly
              ? <>you get one email a week: new tests in your exams, the chapters your results show as weak, and exam notifications.
                If you are away for a week, you may get a short reminder instead, once a month at most.</>
              : <>the weekly email and the reminder are <b>off</b>. {changed && "You will not get them any more."}</>}
          </p>
          {state.weekly
            ? <button className="button" disabled={busy} onClick={() => choose(false)}>Stop the weekly email</button>
            : <button className="button secondary" disabled={busy} onClick={() => choose(true)}>Send it to me again</button>}
          <p className="muted small" style={{ marginTop: 16 }}>
            Login codes and payment emails are not affected. <Link href="/">Back to the home page</Link>
          </p>
        </>
      )}
    </div>
  );
}

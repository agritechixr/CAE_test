"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { ApiError, auth, PREPARING } from "@/lib/auth";

type GoogleId = {
  initialize: (o: { client_id: string; callback: (r: { credential: string }) => void }) => void;
  renderButton: (el: HTMLElement, o: Record<string, unknown>) => void;
};
declare global { interface Window { google?: { accounts: { id: GoogleId } } } }

const SCRIPT = "https://accounts.google.com/gsi/client";
let loading: Promise<void> | null = null;
function loadGoogle(): Promise<void> {
  if (window.google?.accounts) return Promise.resolve();
  loading ??= new Promise<void>((resolve, reject) => {
    const s = document.createElement("script");
    s.src = SCRIPT; s.async = true;
    s.onload = () => resolve();
    s.onerror = () => { loading = null; s.remove(); reject(new Error("Google did not load")); };
    document.head.appendChild(s);
  });
  return loading;
}

// Google refuses to log people in inside other apps' own browsers, so the button would only show an error there.
const insideAnotherApp = () => /Instagram|FBAN|FBAV|; wv\)/.test(navigator.userAgent);

/**
 * "Continue with Google" above the ordinary form (children). Without a client ID on the server, or if Google cannot be
 * reached, only the form is shown. A new student is asked for the mobile number, once.
 */
export default function GoogleLogin({ onDone, children }: { onDone: () => void; children: React.ReactNode }) {
  const [clientId, setClientId] = useState("");
  const [fresh, setFresh] = useState<{ credential: string; name: string; email: string } | null>(null);
  const [phone, setPhone] = useState("");
  const [preparing, setPreparing] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const box = useRef<HTMLDivElement>(null);

  async function send(credential: string, number?: string, goal?: string) {
    setBusy(true);
    setError(null);
    try {
      const r = await auth.google(credential, number, goal);
      if (r.needs_phone) setFresh({ credential, name: r.name, email: r.email });
      else onDone();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Google login did not work. Please use the email code.");
    } finally {
      setBusy(false);
    }
  }
  const latest = useRef(send);
  latest.current = send;

  useEffect(() => {
    if (insideAnotherApp()) return;
    let gone = false;
    auth.googleClientId().then(async ({ client_id }) => {
      if (!client_id) return;
      await loadGoogle();
      if (!gone) setClientId(client_id);
    }).catch(() => { /* the ordinary form is enough */ });
    return () => { gone = true; };
  }, []);

  useEffect(() => {
    if (!clientId || fresh || !box.current || !window.google) return;
    window.google.accounts.id.initialize({ client_id: clientId, callback: (r) => void latest.current(r.credential) });
    window.google.accounts.id.renderButton(box.current, {
      type: "standard", theme: "outline", size: "large", text: "continue_with", shape: "rectangular", locale: "en",
      width: Math.min(400, Math.max(200, Math.floor(box.current.clientWidth))),
    });
  }, [clientId, fresh]);

  if (fresh) {
    return (
      <form className="form" onSubmit={(e) => { e.preventDefault(); void send(fresh.credential, phone, preparing); }}>
        <p>Welcome{fresh.name ? `, ${fresh.name.split(" ")[0]}` : ""}! One last step for <b>{fresh.email}</b>.</p>
        <label>
          Mobile number
          <input type="tel" autoComplete="tel" inputMode="tel" required autoFocus placeholder="10-digit mobile number"
            value={phone} onChange={(e) => setPhone(e.target.value)} />
          <span className="hint">We ask for this only once.</span>
        </label>
        <label>
          Preparing for <span className="muted">(optional)</span>
          <select value={preparing} onChange={(e) => setPreparing(e.target.value)}>
            <option value="">Choose…</option>
            {PREPARING.map((p) => <option key={p.value} value={p.value}>{p.label}</option>)}
          </select>
        </label>
        {error && (
          <p className="error" role="alert">
            {error}{error.includes("mobile number already") && <> You may have signed up before. <Link href="/login" onClick={() => setFresh(null)}>Log in with your mobile number</Link>.</>}
          </p>
        )}
        <button type="submit" className="button" disabled={busy}>{busy ? "Saving…" : "Finish sign up"}</button>
        <div className="row"><button type="button" className="link" onClick={() => { setFresh(null); setError(null); }}>Back</button></div>
      </form>
    );
  }
  return (
    <>
      {clientId && (
        <>
          <div ref={box} className="google-login" />
          {error && <p className="error" role="alert">{error}</p>}
          <div className="or-line">or use your email</div>
        </>
      )}
      {children}
    </>
  );
}

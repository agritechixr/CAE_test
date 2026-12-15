"use client";

import Link from "next/link";
import { useState } from "react";
import { ApiError, announceAuthChange, auth, type Contact, type OtpSent, type User } from "@/lib/auth";
import { useRequireUser } from "@/lib/useUser";

const LABEL: Record<Contact, string> = { email: "Email", phone: "Mobile number" };

function message(err: unknown) {
  return err instanceof ApiError ? err.message : "Something went wrong. Please try again.";
}

/** Small OTP box used for verifying and for changing an email or phone. */
function CodeEntry({ sent, onSubmit, onCancel }: {
  sent: OtpSent;
  onSubmit: (otp: string) => Promise<void>;
  onCancel: () => void;
}) {
  const [otp, setOtp] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  return (
    <form className="form" onSubmit={async (e) => {
      e.preventDefault();
      setBusy(true);
      setError(null);
      try { await onSubmit(otp); } catch (err) { setError(message(err)); setOtp(""); } finally { setBusy(false); }
    }}>
      <p className="hint">{sent.message}</p>
      {sent.dev_otp && <div className="notice">Development mode: your OTP is <b>{sent.dev_otp}</b></div>}
      <label>
        OTP
        <input inputMode="numeric" autoComplete="one-time-code" maxLength={6} required autoFocus value={otp}
          onChange={(e) => setOtp(e.target.value.replace(/\D/g, ""))} />
      </label>
      {error && <p className="error" role="alert">{error}</p>}
      <div className="actions">
        <button className="button small" disabled={busy || otp.length !== 6}>{busy ? "Checking…" : "Confirm"}</button>
        <button type="button" className="link" onClick={onCancel}>Cancel</button>
      </div>
    </form>
  );
}

function ContactRow({ kind, user, onUser }: { kind: Contact; user: User; onUser: (u: User) => void }) {
  const verified = kind === "email" ? user.email_verified : user.phone_verified;
  const [mode, setMode] = useState<"idle" | "verify" | "change">("idle");
  const [sent, setSent] = useState<OtpSent | null>(null);
  const [value, setValue] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  function reset() {
    setMode("idle"); setSent(null); setValue(""); setPassword(""); setError(null);
  }

  async function startVerify() {
    setError(null); setNotice(null); setBusy(true);
    try { setSent(await auth.requestVerification(kind)); setMode("verify"); }
    catch (err) { setError(message(err)); }
    finally { setBusy(false); }
  }

  async function requestChange(e: React.FormEvent) {
    e.preventDefault();
    setError(null); setBusy(true);
    try { setSent(await auth.requestContactChange(kind, value, password)); setPassword(""); }
    catch (err) { setError(message(err)); }
    finally { setBusy(false); }
  }

  return (
    <div className="card">
      <div className="row">
        <div>
          <div className="muted">{LABEL[kind]}</div>
          <strong>{kind === "email" ? user.email : user.phone}</strong>{" "}
          <span className={`badge ${verified ? "ok" : "warn"}`}>{verified ? "Verified" : "Not verified"}</span>
        </div>
        {mode === "idle" && (
          <div className="actions">
            {!verified && <button className="button small" onClick={startVerify} disabled={busy}>Verify</button>}
            <button className="link" onClick={() => { setNotice(null); setMode("change"); }}>Change</button>
          </div>
        )}
      </div>
      {notice && <p className="hint">{notice}</p>}
      {mode === "idle" && error && <p className="error" role="alert">{error}</p>}

      {mode === "verify" && sent && (
        <CodeEntry sent={sent} onCancel={reset} onSubmit={async (otp) => {
          onUser(await auth.confirmVerification(kind, otp));
          reset();
          setNotice(`${LABEL[kind]} verified.`);
        }} />
      )}

      {mode === "change" && !sent && (
        <form className="form" onSubmit={requestChange}>
          <label>
            New {LABEL[kind].toLowerCase()}
            <input required autoFocus type={kind === "email" ? "email" : "tel"} value={value}
              onChange={(e) => setValue(e.target.value)} />
          </label>
          <label>
            Current password
            <input required type="password" autoComplete="current-password" value={password}
              onChange={(e) => setPassword(e.target.value)} />
          </label>
          {error && <p className="error" role="alert">{error}</p>}
          <div className="actions">
            <button className="button small" disabled={busy}>{busy ? "Sending…" : "Send OTP to new " + (kind === "email" ? "email" : "number")}</button>
            <button type="button" className="link" onClick={reset}>Cancel</button>
          </div>
        </form>
      )}
      {mode === "change" && sent && (
        <CodeEntry sent={sent} onCancel={reset} onSubmit={async (otp) => {
          onUser(await auth.confirmContactChange(kind, otp));
          reset();
          setNotice(`${LABEL[kind]} updated and verified.`);
        }} />
      )}
    </div>
  );
}

function NameForm({ user, onUser }: { user: User; onUser: (u: User) => void }) {
  const [name, setName] = useState(user.name);
  const [status, setStatus] = useState<{ ok: boolean; text: string } | null>(null);
  const [busy, setBusy] = useState(false);
  return (
    <form className="form card" onSubmit={async (e) => {
      e.preventDefault();
      setBusy(true); setStatus(null);
      try { onUser(await auth.updateProfile(name)); announceAuthChange(); setStatus({ ok: true, text: "Name saved." }); }
      catch (err) { setStatus({ ok: false, text: message(err) }); }
      finally { setBusy(false); }
    }}>
      <label>
        Full name
        <input required maxLength={100} autoComplete="name" value={name} onChange={(e) => setName(e.target.value)} />
      </label>
      {status && <p className={status.ok ? "hint" : "error"} role="status">{status.text}</p>}
      <div><button className="button small" disabled={busy || name.trim() === user.name}>Save name</button></div>
    </form>
  );
}

function PasswordForm() {
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const [status, setStatus] = useState<{ ok: boolean; text: string } | null>(null);
  const [busy, setBusy] = useState(false);
  return (
    <form className="form card" onSubmit={async (e) => {
      e.preventDefault();
      setBusy(true); setStatus(null);
      try {
        await auth.changePassword(current, next);
        setCurrent(""); setNext("");
        setStatus({ ok: true, text: "Password changed. Other devices have been logged out." });
      } catch (err) { setStatus({ ok: false, text: message(err) }); }
      finally { setBusy(false); }
    }}>
      <label>
        Current password
        <input type="password" required autoComplete="current-password" value={current} onChange={(e) => setCurrent(e.target.value)} />
      </label>
      <label>
        New password
        <input type="password" required minLength={8} maxLength={128} autoComplete="new-password" value={next} onChange={(e) => setNext(e.target.value)} />
        <span className="hint">At least 8 characters, with a letter and a number.</span>
      </label>
      {status && <p className={status.ok ? "hint" : "error"} role="status">{status.text}</p>}
      <div><button className="button small" disabled={busy}>Change password</button></div>
    </form>
  );
}

export default function ProfilePage() {
  const { user, setUser } = useRequireUser();
  if (!user) return <p className="muted">Loading…</p>;
  return (
    <div className="narrow">
      <p className="muted breadcrumb"><Link href="/student">My dashboard</Link> › Profile</p>
      <h1>Your profile</h1>
      <h2>Name</h2>
      <NameForm user={user} onUser={setUser} />
      <h2>Contact details</h2>
      <ContactRow kind="email" user={user} onUser={setUser} />
      <ContactRow kind="phone" user={user} onUser={setUser} />
      <h2>Password</h2>
      <PasswordForm />
      <p className="muted">Member since {new Date(user.created_at).toLocaleDateString("en-IN", { dateStyle: "medium" })}</p>
    </div>
  );
}

"use client";

import { useEffect, useState } from "react";
import { ApiError, auth, type OtpSent, type User } from "@/lib/auth";

type Props = {
  identifier: string;
  sent: OtpSent;
  onResent: (sent: OtpSent) => void;
  onVerified: (user: User) => void;
  onChangeIdentifier?: () => void;
  /** A new account whose email may be mistyped: called with the corrected address and the code sent there. */
  onEmailCorrected: (email: string, sent: OtpSent) => void;
  /** Known right after sign-up; otherwise the student types it. */
  password?: string;
};

export default function OtpForm({ identifier, sent, onResent, onVerified, onChangeIdentifier, onEmailCorrected, password }: Props) {
  const [correcting, setCorrecting] = useState(false);
  const [otp, setOtp] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [wait, setWait] = useState(sent.resend_after_seconds);

  useEffect(() => {
    if (wait <= 0) return;
    const t = setTimeout(() => setWait((w) => w - 1), 1000);
    return () => clearTimeout(t);
  }, [wait]);

  async function verify(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      onVerified(await auth.verifyOtp(identifier, otp));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not verify the OTP.");
      setOtp("");
    } finally {
      setBusy(false);
    }
  }

  async function resend() {
    setError(null);
    try {
      const again = await auth.requestOtp(identifier);
      onResent(again);
      setWait(again.resend_after_seconds);
    } catch (err) {
      if (err instanceof ApiError && err.retryAfter) setWait(err.retryAfter);
      setError(err instanceof ApiError ? err.message : "Could not send a new OTP.");
    }
  }

  if (correcting) {
    return (
      <CorrectEmail identifier={identifier} password={password} onCancel={() => setCorrecting(false)}
        onDone={(email, again) => {
          setCorrecting(false); setOtp(""); setError(null); setWait(again.resend_after_seconds);
          onEmailCorrected(email, again);
        }} />
    );
  }
  return (
    <form onSubmit={verify} className="form">
      <p>{sent.message} It is valid for {Math.round(sent.expires_in_seconds / 60)} minutes.</p>
      {sent.can_correct_email && (
        <p className="email-check">
          {identifier.includes("@") && <>Is this your email? <b>{identifier}</b><br /></>}
          <button type="button" className="link" onClick={() => setCorrecting(true)}>Wrong email? Correct it</button>
        </p>
      )}
      {sent.channel === "email" && !sent.dev_otp && (
        <div className="notice" role="status">
          <b>📩 Check your Spam folder too.</b> Can&apos;t see it within a minute? Look in your <b>Spam</b>, <b>Promotions</b> or <b>Updates</b> folder (or search your mail for the code). If it is there,
          open it and choose <b>&ldquo;Report not spam&rdquo;</b> (or move it to the Inbox) so the next code arrives
          in your Inbox.
        </div>
      )}
      {sent.dev_otp && (
        <div className="notice">Development mode: no SMS/email service yet. Your OTP is <b>{sent.dev_otp}</b></div>
      )}
      <label>
        Enter OTP
        <input
          inputMode="numeric"
          autoComplete="one-time-code"
          pattern="\d{6}"
          maxLength={6}
          required
          autoFocus
          value={otp}
          onChange={(e) => setOtp(e.target.value.replace(/\D/g, ""))}
        />
      </label>
      {error && <p className="error" role="alert">{error}</p>}
      <button type="submit" className="button" disabled={busy || otp.length !== 6}>
        {busy ? "Verifying…" : "Verify and log in"}
      </button>
      <div className="row">
        <button type="button" className="link" onClick={resend} disabled={wait > 0}>
          {wait > 0 ? `Resend OTP in ${wait}s` : "Resend OTP"}
        </button>
        {onChangeIdentifier && (
          <button type="button" className="link" onClick={onChangeIdentifier}>Use a different email/phone</button>
        )}
      </div>
    </form>
  );
}

/** Puts right an email address that was mistyped at sign-up, and sends the code there. */
function CorrectEmail({ identifier, password, onDone, onCancel }: {
  identifier: string; password?: string; onDone: (email: string, sent: OtpSent) => void; onCancel: () => void;
}) {
  const [email, setEmail] = useState(identifier.includes("@") ? identifier : "");
  const [typed, setTyped] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      onDone(email.trim(), await auth.correctEmail(identifier, password || typed, email.trim()));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not correct the email. Please try again.");
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} className="form">
      <p>Type your correct email address. We will send a new code there. Your account stays the same.</p>
      <label>
        Correct email
        <input type="email" autoComplete="email" required autoFocus value={email} onChange={(e) => setEmail(e.target.value)} />
      </label>
      {!password && (
        <label>
          Password
          <input type="password" autoComplete="current-password" required value={typed} onChange={(e) => setTyped(e.target.value)} />
          <span className="hint">The password you chose when you signed up.</span>
        </label>
      )}
      {error && <p className="error" role="alert">{error}</p>}
      <button type="submit" className="button" disabled={busy}>{busy ? "Sending…" : "Save and send a new code"}</button>
      <div className="row"><button type="button" className="link" onClick={onCancel}>Back</button></div>
    </form>
  );
}

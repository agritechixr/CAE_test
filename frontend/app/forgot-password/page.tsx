"use client";

import Link from "next/link";
import { useState } from "react";
import { ApiError, auth, type OtpSent } from "@/lib/auth";

export default function ForgotPasswordPage() {
  const [identifier, setIdentifier] = useState("");
  const [sent, setSent] = useState<OtpSent | null>(null);
  const [otp, setOtp] = useState("");
  const [password, setPassword] = useState("");
  const [done, setDone] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function run(action: () => Promise<void>) {
    setBusy(true);
    setError(null);
    try {
      await action();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Something went wrong. Please try again.");
    } finally {
      setBusy(false);
    }
  }

  if (done) {
    return (
      <div className="auth-card">
        <h1>Password updated</h1>
        <p>You have been logged out on all devices. Log in again to continue.</p>
        <Link href="/login" className="button">Log in</Link>
      </div>
    );
  }

  return (
    <div className="auth-card">
      <h1>Reset your password</h1>
      {!sent ? (
        <form className="form" onSubmit={(e) => { e.preventDefault(); run(async () => setSent(await auth.forgotPassword(identifier))); }}>
          <label>
            Registered email or mobile number
            <input required autoFocus autoComplete="username" value={identifier} onChange={(e) => setIdentifier(e.target.value)} />
          </label>
          {error && <p className="error" role="alert">{error}</p>}
          <button className="button" disabled={busy}>{busy ? "Sending…" : "Send OTP"}</button>
        </form>
      ) : (
        <form className="form" onSubmit={(e) => { e.preventDefault(); run(async () => { await auth.resetPassword(identifier, otp, password); setDone(true); }); }}>
          <p>{sent.message}</p>
          {sent.dev_otp && <div className="notice">Development mode: your OTP is <b>{sent.dev_otp}</b></div>}
          <label>
            OTP
            <input inputMode="numeric" autoComplete="one-time-code" maxLength={6} required value={otp}
              onChange={(e) => setOtp(e.target.value.replace(/\D/g, ""))} />
          </label>
          <label>
            New password
            <input type="password" autoComplete="new-password" minLength={8} maxLength={128} required value={password}
              onChange={(e) => setPassword(e.target.value)} />
            <span className="hint">At least 8 characters, with a letter and a number.</span>
          </label>
          {error && <p className="error" role="alert">{error}</p>}
          <button className="button" disabled={busy || otp.length !== 6}>{busy ? "Saving…" : "Set new password"}</button>
          <button type="button" className="link" onClick={() => { setSent(null); setOtp(""); }}>Start again</button>
        </form>
      )}
      <p className="muted"><Link href="/login">Log in with your password</Link></p>
    </div>
  );
}

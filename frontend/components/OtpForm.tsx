"use client";

import { useEffect, useState } from "react";
import { ApiError, auth, type OtpSent, type User } from "@/lib/auth";

type Props = {
  identifier: string;
  sent: OtpSent;
  onResent: (sent: OtpSent) => void;
  onVerified: (user: User) => void;
  onChangeIdentifier?: () => void;
};

export default function OtpForm({ identifier, sent, onResent, onVerified, onChangeIdentifier }: Props) {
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

  return (
    <form onSubmit={verify} className="form">
      <p>{sent.message} It is valid for {Math.round(sent.expires_in_seconds / 60)} minutes.</p>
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

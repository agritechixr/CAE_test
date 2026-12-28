"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import GoogleLogin from "@/components/GoogleLogin";
import OtpForm from "@/components/OtpForm";
import { ApiError, announceAuthChange, auth, safeNext, type OtpSent } from "@/lib/auth";

export default function LoginPage() {
  return (
    <Suspense>
      <LoginPageInner />
    </Suspense>
  );
}

function LoginPageInner() {
  const router = useRouter();
  const next = safeNext(useSearchParams().get("next"));
  const [identifier, setIdentifier] = useState("");

  // Already logged in (the login lasts 30 days): go straight on instead of asking for a new code.
  useEffect(() => {
    auth.me().then(() => router.replace(next)).catch(() => { /* not logged in: show the form */ });
  }, [router, next]);
  const [sent, setSent] = useState<OtpSent | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function sendOtp(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      setSent(await auth.requestOtp(identifier));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not send the OTP.");
    } finally {
      setBusy(false);
    }
  }

  const done = () => {
    announceAuthChange();
    router.push(next);
  };

  return (
    <div className="auth-card">
      <h1>Log in</h1>
      {!sent ? (
        <GoogleLogin onDone={done}>
        <form onSubmit={sendOtp} className="form">
          <label>
            Email or mobile number
            <input
              autoComplete="username"
              required
              autoFocus
              value={identifier}
              onChange={(e) => setIdentifier(e.target.value)}
              placeholder="you@example.com or 98765 43210"
            />
          </label>
          {error && (
            <p className="error" role="alert">
              {error} {error.includes("sign up") && <Link href="/signup">Sign up</Link>}
            </p>
          )}
          <button type="submit" className="button" disabled={busy}>{busy ? "Sending…" : "Send OTP"}</button>
        </form>
        </GoogleLogin>
      ) : (
        <OtpForm
          identifier={identifier}
          sent={sent}
          onResent={setSent}
          onEmailCorrected={(email, again) => { setIdentifier(email); setSent(again); }}
          onVerified={done}
          onChangeIdentifier={() => setSent(null)}
        />
      )}
      <p className="muted">
        New here? <Link href="/signup">Create an account</Link> · <Link href="/forgot-password">Forgot password?</Link>
        <br />Not ready yet? <Link href="/try">Try 10 questions without an account →</Link>
      </p>
    </div>
  );
}

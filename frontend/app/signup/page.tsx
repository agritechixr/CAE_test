"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import GoogleLogin from "@/components/GoogleLogin";
import OtpForm from "@/components/OtpForm";
import { ApiError, announceAuthChange, auth, safeNext, PREPARING, type OtpSent } from "@/lib/auth";

export default function SignupPage() {
  return (
    <Suspense>
      <SignupPageInner />
    </Suspense>
  );
}

function SignupPageInner() {
  const router = useRouter();
  const next = safeNext(useSearchParams().get("next"));
  const [form, setForm] = useState({ name: "", email: "", phone: "", password: "", preparing: "" });

  // Already logged in (the login lasts 30 days): go straight on instead of asking for a new code.
  useEffect(() => {
    auth.me().then(() => router.replace(next)).catch(() => { /* not logged in: show the form */ });
  }, [router, next]);
  const [sent, setSent] = useState<OtpSent | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const set = (key: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) =>
    setForm({ ...form, [key]: e.target.value });

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await auth.signup(form);
      // Verify the new account straight away with an OTP to the email address.
      setSent(await auth.requestOtp(form.email));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not create the account.");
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
      <h1>Create your account</h1>
      {!sent ? (
        <GoogleLogin onDone={done}>
        <form onSubmit={submit} className="form">
          <label>
            Full name
            <input autoComplete="name" required minLength={2} maxLength={100} value={form.name} onChange={set("name")} />
          </label>
          <label>
            Email
            <input type="email" autoComplete="email" required value={form.email} onChange={set("email")} />
          </label>
          <label>
            Mobile number
            <input
              type="tel"
              autoComplete="tel"
              inputMode="tel"
              required
              placeholder="10-digit mobile number"
              value={form.phone}
              onChange={set("phone")}
            />
          </label>
          <label>
            Password
            <input
              type="password"
              autoComplete="new-password"
              required
              minLength={8}
              maxLength={128}
              value={form.password}
              onChange={set("password")}
            />
            <span className="hint">At least 8 characters, with a letter and a number.</span>
          </label>
          <label>
            Preparing for <span className="muted">(optional)</span>
            <select value={form.preparing} onChange={set("preparing")}>
              <option value="">Choose…</option>
              {PREPARING.map((p) => <option key={p.value} value={p.value}>{p.label}</option>)}
            </select>
          </label>
          {error && (
            <p className="error" role="alert">
              {error} {error.includes("already exists") && <Link href="/login">Log in instead</Link>}
              {error.includes("mobile number already") && <><br />Typed a wrong email last time? Log in with your mobile number, then choose &ldquo;Wrong email? Correct it&rdquo;.</>}
            </p>
          )}
          <p className="notice">
            <b>📩 Check your Spam folder.</b> We email you a 6-digit code to confirm your account. It sometimes lands in <b>Spam</b>, <b>Promotions</b>,
            <b> Updates</b> or another mail folder, so look there too if it is not in your Inbox within a minute.
          </p>
          <button type="submit" className="button" disabled={busy}>{busy ? "Creating…" : "Sign up"}</button>
        </form>
        </GoogleLogin>
      ) : (
        <OtpForm
          identifier={form.email}
          sent={sent}
          onResent={setSent}
          password={form.password}
          onEmailCorrected={(email, again) => { setForm({ ...form, email }); setSent(again); }}
          onVerified={done}
        />
      )}
      <p className="muted">Already registered? <Link href="/login">Log in</Link></p>
    </div>
  );
}

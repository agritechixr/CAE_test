"use client";

import Link from "next/link";
import { useParams, usePathname, useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import MathText from "@/components/MathText";
import { ApiError, auth, type User } from "@/lib/auth";
import {
  dateIN, daysLeft, payWithRazorpay, rupees, series as api, SOURCE_LABEL, type Quote, type SeriesDetail,
} from "@/lib/series";
import { KIND_LABEL } from "@/lib/tests";

function newKey() {
  return (crypto.randomUUID?.() ?? `${Date.now()}-${Math.random()}`).replace(/[^A-Za-z0-9_-]/g, "");
}

export default function SeriesPage() {
  const { slug } = useParams<{ slug: string }>();
  const pathname = usePathname();
  const router = useRouter();
  const [s, setS] = useState<SeriesDetail | null>(null);
  const [user, setUser] = useState<User | null | undefined>(undefined);
  const [coupon, setCoupon] = useState("");
  const [quote, setQuote] = useState<Quote | null>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  // One key per purchase attempt: a double click or retry re-uses the same order.
  const idem = useRef(newKey());

  const load = useCallback(() => api.get(slug).then(setS).catch((err) =>
    setError(err instanceof ApiError ? err.message : "Could not load the test series.")), [slug]);

  useEffect(() => {
    load();
    auth.me().then(setUser).catch(() => setUser(null));
  }, [load]);

  if (!s) return error ? <p className="error">{error}</p> : <p className="muted">Loading…</p>;

  const loginHref = `/login?next=${encodeURIComponent(pathname)}`;
  const active = s.access?.active;
  const amount = quote ? quote.amount_paise : s.price_paise;

  async function applyCoupon() {
    setError(null);
    try {
      setQuote(coupon.trim() ? await api.quote(slug, coupon.trim()) : null);
    } catch (err) {
      setQuote(null);
      setError(err instanceof ApiError ? err.message : "Could not check the coupon.");
    }
  }

  async function done(text: string) {
    idem.current = newKey();
    setMessage(text);
    setQuote(null);
    setCoupon("");
    await load();
  }

  async function enroll() {
    setBusy(true);
    setError(null);
    try {
      await api.enroll(slug);
      await done("You are enrolled. The tests are unlocked.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not enrol.");
    } finally {
      setBusy(false);
    }
  }

  async function buy(simulate = false) {
    if (!user) return router.push(loginHref);
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      const checkout = await api.order(slug, quote?.coupon_code ?? null, idem.current);
      if (checkout.status === "paid") {
        await done("The coupon covered the full price: your access is active.");
      } else if (simulate) {
        await api.simulate(checkout.order_id);
        await done("Test payment done (development mode). Your access is active.");
      } else {
        const result = await payWithRazorpay(checkout);
        if (!result) {
          setMessage("Payment window closed. You have not been charged; you can try again.");
        } else {
          setMessage("Payment received, confirming…");
          await api.verify(checkout.order_id, result);
          await done("Payment successful. Your access is active, and the receipt is in My purchases.");
        }
      }
    } catch (err) {
      idem.current = newKey();
      setError(err instanceof Error ? err.message : "The payment did not go through.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <p className="muted breadcrumb"><Link href="/series">Test series</Link> › {s.exam_name}</p>
      <h1>{s.title}</h1>
      <p className="muted">
        {s.exam_name} · {s.test_count} test{s.test_count === 1 ? "" : "s"} · access for {s.validity_days} days
      </p>
      {s.description && <div className="card"><MathText text={s.description} /></div>}

      <div className="card buy-box">
        {active ? (
          <>
            <p>
              <span className="badge ok">Active</span> {SOURCE_LABEL[s.access!.source]} · valid until{" "}
              <b>{dateIN(s.access!.valid_until)}</b> ({daysLeft(s.access!.valid_until)} days left)
            </p>
            {!s.is_free && <p className="small muted">Buying again adds {s.validity_days} days after your current end date.</p>}
          </>
        ) : s.access ? (
          <p><span className="badge warn">Expired</span> Your access ended on {dateIN(s.access.valid_until)}.</p>
        ) : null}

        {s.is_free ? (
          !active && (user ? (
            <button className="button" disabled={busy} onClick={enroll}>{busy ? "Enrolling…" : "Enrol free"}</button>
          ) : <Link className="button" href={loginHref}>Log in to enrol free</Link>)
        ) : (
          <>
            <p className="price">
              {quote && quote.discount_paise > 0 && <s className="muted">{rupees(quote.list_price_paise)}</s>} {rupees(amount)}
              {quote?.coupon_code && <span className="badge free">{quote.coupon_code}: −{rupees(quote.discount_paise)}</span>}
            </p>
            {user ? (
              <>
                <div className="inline-form">
                  <input aria-label="Coupon code" placeholder="Coupon code" value={coupon} maxLength={40}
                         onChange={(e) => setCoupon(e.target.value.toUpperCase())} />
                  <button className="button secondary small" type="button" disabled={busy} onClick={applyCoupon}>Apply</button>
                </div>
                <p className="actions">
                  <button className="button" disabled={busy} onClick={() => buy(false)}>
                    {busy ? "Please wait…" : active ? `Extend for ${rupees(amount)}` : `Buy for ${rupees(amount)}`}
                  </button>
                  {s.payments_mode === "fake" && (
                    <button className="button secondary" disabled={busy} onClick={() => buy(true)}
                            title="Development only: no real payment">Simulate payment (dev)</button>
                  )}
                </p>
                <p className="small muted">Secure payment by Razorpay: UPI, cards, net banking and wallets.</p>
              </>
            ) : (
              <Link className="button" href={loginHref}>Log in to buy</Link>
            )}
          </>
        )}
        {message && <p className="ok-text" role="status">{message}</p>}
        {error && <p className="error" role="alert">{error}</p>}
      </div>

      <h2>Tests in this series</h2>
      {s.tests.length === 0 ? <p className="muted">Tests will be added soon.</p> : (
        <div className="table-wrap">
          <table>
            <thead><tr><th>Test</th><th>Type</th><th>Questions</th><th>Time</th><th></th></tr></thead>
            <tbody>
              {s.tests.map((t) => {
                const later = t.available_from && new Date(t.available_from) > new Date();
                const open = (t.is_free || active) && !later;
                return (
                  <tr key={t.slug}>
                    <td>{t.title} {t.is_free && <span className="badge free">Free demo</span>}</td>
                    <td>{KIND_LABEL[t.kind]}</td>
                    <td>{t.question_count}</td>
                    <td>{t.duration_minutes} min</td>
                    <td>
                      {later ? <span className="muted small">Opens {dateIN(t.available_from!)}</span>
                        : open ? <Link href={user ? `/student/tests/${t.slug}` : loginHref}>Take test →</Link>
                        : <span className="muted small">🔒 Locked</span>}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}

"use client";

import Link from "next/link";
import { useParams, usePathname, useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import MathText from "@/components/MathText";
import { ApiError, auth, type User } from "@/lib/auth";
import {
  dateIN, daysLeft, noEndShown, payWithRazorpay, rupees, series as api, SOURCE_LABEL, type Quote, type SeriesDetail,
} from "@/lib/series";
import { FREE_LABEL } from "@/lib/freeoffer";
import { KIND_LABEL } from "@/lib/tests";
import Icon from "@/components/Icon";
import UpiPay from "@/components/UpiPay";

/** An active pack can be bought again only in its last days (the API has the same limit: EXTEND_DAYS in series.py). */
const EXTEND_DAYS = 30;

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
  const [early, setEarly] = useState<{ total: number; left: number } | null | undefined>(undefined); // undefined: not known yet
  // One key per purchase attempt: a double click or retry re-uses the same order.
  const idem = useRef(newKey());

  const load = useCallback(() => api.get(slug).then(setS).catch((err) =>
    setError(err instanceof ApiError ? err.message : "Could not load the test series.")), [slug]);

  useEffect(() => {
    load();
    auth.me().then(setUser).catch(() => setUser(null));
    api.earlyOffer().then(setEarly).catch(() => setEarly(null));
  }, [load]);

  async function claimEarly() {
    setBusy(true);
    setError(null);
    try {
      const opened = await api.claimEarly();
      await load();
      if (opened.length) setMessage("Done: every exam pack is open to you, free.");
      else {
        setEarly(null);
        setError("Sorry, all the free places have just been taken.");
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not open the free access. Please try again.");
    } finally {
      setBusy(false);
    }
  }

  // The launch offer applies by itself for logged-in students (they can still type another code).
  const tried = useRef(false);
  useEffect(() => {
    if (!s?.offer_code || s.admin_view || s.access?.active || !user || quote || tried.current) return;
    tried.current = true;
    setCoupon(s.offer_code);
    api.quote(slug, s.offer_code).then(setQuote).catch(() => setCoupon(""));
  }, [s, user, quote, slug]);

  if (!s) return error ? <p className="error">{error}</p> : <p className="muted">Loading…</p>;

  const loginHref = `/login?next=${encodeURIComponent(pathname)}`;
  const active = s.access?.active;
  // Someone who has the pack is never asked to pay, except to extend it in its last days.
  const covered = !!active && !s.is_free && daysLeft(s.access!.valid_until) > EXTEND_DAYS;
  const admin = !!s.admin_view;
  const offer = !!early && early.left > 0; // while the free places last, the page names no length of access
  const amount = quote ? quote.amount_paise : s.price_paise;
  const c = s.contents ?? {};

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
        {s.exam_name} · {s.test_count} test{s.test_count === 1 ? "" : "s"}{!offer && <> · access for {s.validity_days} days</>}
      </p>
      <ul className="pack-contents">
        <li><b>{c.previous_year ?? 0}</b> previous-year paper{c.previous_year === 1 ? "" : "s"}</li>
        <li><b>{c.full_length ?? 0}</b> full-length mock test{c.full_length === 1 ? "" : "s"}</li>
        <li><b>{c.chapter ?? 0}</b> chapter-wise test{c.chapter === 1 ? "" : "s"}</li>
        {offer ? <li>New tests included</li>
          : <li><b>{Math.round(s.validity_days / 30.4) >= 12 ? "1 year" : `${s.validity_days} days`}</b> access, new tests included</li>}
      </ul>
      {s.description && <div className="card"><MathText text={offer ? s.description.replace(" for 1 year", "") : s.description} /></div>}

      <div className="card buy-box">
        {admin && !active ? (
          <p><span className="badge ok">Admin / tester</span> Every test in this pack is open to you without buying, so you
            can check it as students see it.</p>
        ) : active ? (
          <>
            <p>
              <span className="badge ok">Active</span> {SOURCE_LABEL[s.access!.source]}
              {!noEndShown(s.access!) && <> · valid until <b>{dateIN(s.access!.valid_until)}</b> ({daysLeft(s.access!.valid_until)} days left)</>}
            </p>
            {covered ? <p><b>You already have this pack. There is nothing to pay.</b> Choose a test below to start.</p>
              : !s.is_free && <p className="small muted">Buying again adds {s.validity_days} days after your current end date.</p>}
          </>
        ) : s.access ? (
          <p><span className="badge warn">Expired</span> Your access ended on {dateIN(s.access.valid_until)}.</p>
        ) : null}

        {!admin && !active && !s.is_free && early && early.left > 0 && (
          <div className="offer-note">
            <p><Icon name="tag" size={16} /> <b>Free for the first {early.total} students:</b> this pack and every other
              exam pack. <b>{early.left}</b> places left.</p>
            {user ? (
              <button className="button" disabled={busy} onClick={claimEarly}>{busy ? "Please wait…" : "Get it free"}</button>
            ) : (
              <p className="actions"><Link className="button" href={`/signup?next=${encodeURIComponent(pathname)}`}>Sign up free</Link>{" "}
                <Link className="button secondary" href={loginHref}>Log in</Link></p>
            )}
          </div>
        )}
        {admin || covered || (!active && !s.is_free && (early === undefined || (early && early.left > 0))) ? null : s.is_free ? (
          !active && (user ? (
            <button className="button" disabled={busy} onClick={enroll}>{busy ? "Enrolling…" : "Enrol free"}</button>
          ) : <Link className="button" href={loginHref}>Log in to enrol free</Link>)
        ) : (
          <>
            {s.offer_price_paise != null && !(quote && quote.discount_paise > 0) && !(early && early.left > 0) && (
              <p className="offer-note"><Icon name="tag" size={16} /> <b>Launch offer:</b> {rupees(s.offer_price_paise)} instead of {rupees(s.price_paise)} for
                the first students. {user ? "Applying it…" : "Log in to get it: it is applied automatically."}</p>
            )}
            {quote?.coupon_code && quote.coupon_code === s.offer_code && (
              <p className="offer-note"><Icon name="check" size={16} /> <b>Launch offer applied:</b> you save {rupees(quote.discount_paise)}.</p>
            )}
            <p className="price">
              {!quote && s.offer_price_paise != null ? (
                <><s className="muted">{rupees(s.price_paise)}</s> {rupees(s.offer_price_paise)} <span className="muted small">with the launch offer</span></>
              ) : (
                <>
                  {quote && quote.discount_paise > 0 && <s className="muted">{rupees(quote.list_price_paise)}</s>} {rupees(amount)}
                  {quote?.coupon_code && <span className="badge free">{quote.coupon_code}: −{rupees(quote.discount_paise)}</span>}
                </>
              )}
            </p>
            {user ? (
              <>
                <div className="inline-form">
                  <input aria-label="Coupon code" placeholder="Coupon code" value={coupon} maxLength={40}
                         onChange={(e) => setCoupon(e.target.value.toUpperCase())} />
                  <button className="button secondary small" type="button" disabled={busy} onClick={applyCoupon}>Apply</button>
                </div>
                {s.payments_mode === "upi" && amount > 0 ? (
                  s.upi_id && <UpiPay slug={slug} title={s.title} upiId={s.upi_id} upiName={s.upi_name}
                                      amountPaise={amount} user={user} />
                ) : (<>
                <p className="actions">
                  <button className="button" disabled={busy} onClick={() => buy(false)}>
                    {busy ? "Please wait…" : amount === 0 ? "Get access with this coupon" : active ? `Extend for ${rupees(amount)}` : `Buy for ${rupees(amount)}`}
                  </button>
                  {s.payments_mode === "fake" && (
                    <button className="button secondary" disabled={busy} onClick={() => buy(true)}
                            title="Development only: no real payment">Simulate payment (dev)</button>
                  )}
                </p>
                {s.payments_mode === "razorpay" && (
                  <p className="small muted">Secure payment by Razorpay: UPI, cards, net banking and wallets.</p>
                )}
                </>)}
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
                const open = (t.is_free || active || admin) && !later;
                return (
                  <tr key={t.slug}>
                    <td>{t.title} {t.is_free && <span className="badge free">Free</span>}</td>
                    <td>{KIND_LABEL[t.kind]}</td>
                    <td>{t.question_count}</td>
                    <td>{t.duration_minutes} min</td>
                    <td>
                      {later ? <span className="muted small">Opens {dateIN(t.available_from!)}</span>
                        : open ? <Link href={user ? `/student/tests/${t.slug}` : loginHref}>Take test →</Link>
                        : early && early.left > 0 ? (user ? <span className="small">Free: press “Get it free” above</span>
                          : <Link href={`/signup?next=${encodeURIComponent(`/student/tests/${t.slug}`)}`}>{FREE_LABEL}</Link>)
                        : <span className="muted small"><Icon name="lock" size={14} /> Locked</span>}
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

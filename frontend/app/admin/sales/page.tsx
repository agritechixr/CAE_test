"use client";

import { useEffect, useState } from "react";
import { ApiError } from "@/lib/auth";
import {
  adminSeries, dateIN, ORDER_LABEL, rupees, SOURCE_LABEL, type AccessRow, type AdminOrder, type AdminSeries, type Coupon,
  type CouponIn, type OrderStatus, type Sales,
} from "@/lib/series";

const NEW_COUPON = { code: "", kind: "percent" as CouponIn["kind"], value: "10", max_discount_rupees: "", min_order_rupees: "",
                     series_slug: "", max_redemptions: "", valid_until: "", is_active: true, student: "" };

/** A code that is hard to guess: a short prefix and 6 letters/digits without look-alikes (0/O, 1/I/L). */
function randomCode(prefix: string): string {
  const abc = "ABCDEFGHJKMNPQRSTUVWXYZ23456789";
  const bytes = crypto.getRandomValues(new Uint8Array(6));
  const tail = Array.from(bytes, (b) => abc[b % abc.length]).join("");
  const head = prefix.replace(/[^A-Za-z0-9]/g, "").toUpperCase().slice(0, 8) || "AE";
  return `${head}-${tail}`;
}

/** Sales: revenue, orders, discount coupons and students' access. */
const ALL_PACKS = "__all__";

export default function SalesPage() {
  const [sales, setSales] = useState<Sales | null>(null);
  const [orders, setOrders] = useState<AdminOrder[]>([]);
  const [status, setStatus] = useState<OrderStatus | "">("");
  const [coupons, setCoupons] = useState<Coupon[]>([]);
  const [series, setSeries] = useState<AdminSeries[]>([]);
  const [access, setAccess] = useState<AccessRow[]>([]);
  const [coupon, setCoupon] = useState(NEW_COUPON);
  const [grant, setGrant] = useState({ identifier: "", series_slug: "", days: "365", note: "" });
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const fail = (err: unknown) => setError(err instanceof ApiError ? err.message : "Something went wrong.");
  const loadAll = () => {
    adminSeries.sales().then(setSales).catch(fail);
    adminSeries.coupons().then(setCoupons).catch(fail);
    adminSeries.access().then(setAccess).catch(fail);
  };
  useEffect(() => {
    loadAll();
    adminSeries.list().then((s) => { setSeries(s); setGrant((g) => ({ ...g, series_slug: g.series_slug || s[0]?.slug || "" })); }).catch(fail);
  }, []);
  useEffect(() => { adminSeries.orders(status || undefined).then(setOrders).catch(fail); }, [status]);

  async function addCoupon(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    const n = (v: string) => (v ? Number(v) : null);
    try {
      const c = await adminSeries.createCoupon({
        code: coupon.code, kind: coupon.kind, value: Number(coupon.value), max_discount_rupees: n(coupon.max_discount_rupees),
        min_order_rupees: n(coupon.min_order_rupees), series_slug: coupon.series_slug || null, max_redemptions: n(coupon.max_redemptions),
        valid_from: null, valid_until: coupon.valid_until ? new Date(coupon.valid_until + "T23:59:59").toISOString() : null,
        is_active: true, student: coupon.student.trim() || null,
      });
      setNotice(`Coupon ${c.code} created${c.student ? ` for ${c.student} only` : ""}. Copy it and send it to the student.`);
      setCoupon(NEW_COUPON);
      loadAll();
    } catch (err) { fail(err); }
  }

  async function toggleCoupon(c: Coupon) {
    try {
      await adminSeries.updateCoupon(c.id, {
        code: c.code, kind: c.kind, value: c.kind === "flat" ? c.value / 100 : c.value,
        max_discount_rupees: c.max_discount_paise != null ? c.max_discount_paise / 100 : null,
        min_order_rupees: c.min_order_paise != null ? c.min_order_paise / 100 : null, series_slug: c.series_slug,
        max_redemptions: c.max_redemptions, valid_from: c.valid_from, valid_until: c.valid_until, is_active: !c.is_active,
        student: c.student,
      });
      loadAll();
    } catch (err) { fail(err); }
  }

  async function giveAccess(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      const slugs = grant.series_slug === ALL_PACKS ? series.map((s) => s.slug) : [grant.series_slug];
      let row = null;
      for (const slug of slugs) {
        row = await adminSeries.grant({ identifier: grant.identifier, series_slug: slug, days: Number(grant.days), note: grant.note || null });
      }
      if (row) {
        setNotice(slugs.length > 1
          ? `${row.user_name ?? "Student"} has access to all ${slugs.length} packs (every paid test) until ${dateIN(row.valid_until)} or later.`
          : `${row.user_name ?? "Student"} has access to ${row.series_title} until ${dateIN(row.valid_until)}.`);
      }
      setGrant({ ...grant, identifier: "", note: "" });
      loadAll();
    } catch (err) { fail(err); }
  }

  async function revoke(a: AccessRow) {
    const note = prompt(`End ${a.user_name ?? "this student"}'s access to ${a.series_title} now? Reason (optional):`);
    if (note === null) return;
    try {
      await adminSeries.revoke({ user_id: a.user_id, series_slug: a.series_slug, note: note || null });
      loadAll();
    } catch (err) { fail(err); }
  }

  const seriesTitle = (slug: string | null) => (slug ? series.find((s) => s.slug === slug)?.title ?? slug : "Any series");

  return (
    <>
      <h1>Sales</h1>
      {error && <p className="error" role="alert">{error}</p>}
      {notice && <p className="ok-text" role="status">{notice}</p>}
      {sales && (
        <div className="stats">
          <div className="stat"><span>Revenue</span><b>{rupees(sales.revenue_paise)}</b></div>
          <div className="stat"><span>Paid orders</span><b>{sales.paid_orders}</b></div>
          <div className="stat"><span>Students with access now</span><b>{sales.active_students}</b></div>
          <div className="stat"><span>Unpaid · failed · refunded</span><b>{sales.pending_orders} · {sales.failed_orders} · {sales.refunded_orders}</b></div>
        </div>
      )}

      <h2>Orders</h2>
      <div className="status-tabs">
        {(["", "paid", "created", "failed", "refunded"] as const).map((s) => (
          <button key={s} className={status === s ? "active" : undefined} onClick={() => setStatus(s)}>{s ? ORDER_LABEL[s] : "All"}</button>
        ))}
      </div>
      {orders.length === 0 ? <p className="muted">No orders.</p> : (
        <div className="table-wrap">
          <table>
            <thead><tr><th>Date</th><th>Student</th><th>Series</th><th>Amount</th><th>Status</th><th>Razorpay</th></tr></thead>
            <tbody>
              {orders.map((o) => (
                <tr key={o.order_id}>
                  <td>{dateIN(o.paid_at ?? o.created_at)}</td>
                  <td>{o.user_name ?? "—"}<div className="muted small">{o.user_email}</div></td>
                  <td>{o.series_title}</td>
                  <td>{rupees(o.amount_paise)}{o.coupon_code && <div className="muted small">{o.coupon_code} −{rupees(o.discount_paise)}</div>}</td>
                  <td><span className={`badge ${o.status === "paid" ? "ok" : o.status === "created" ? "" : "archived"}`}>{ORDER_LABEL[o.status]}</span>
                    {o.failure_reason && <div className="muted small">{o.failure_reason}</div>}</td>
                  <td className="small">{o.payment_id ?? o.razorpay_order_id ?? o.provider}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <h2>Discount coupons</h2>
      <form className="card form compact" onSubmit={addCoupon}>
        <div className="grid three tight">
          <label>Code
            <span className="inline-form">
              <input required minLength={3} maxLength={40} pattern="[A-Za-z0-9_-]+" value={coupon.code}
                     onChange={(e) => setCoupon({ ...coupon, code: e.target.value.toUpperCase() })} placeholder="GATE20" />
              <button type="button" className="button secondary small" title="Make a random code that is hard to guess"
                      onClick={() => setCoupon({ ...coupon, code: randomCode(coupon.student.split("@")[0] || coupon.series_slug.split("-")[0]) })}>
                Generate</button>
            </span></label>
          <label>Only for this student (optional)
            <input value={coupon.student} maxLength={320} placeholder="their email or mobile"
                   onChange={(e) => setCoupon({ ...coupon, student: e.target.value })} /></label>
          <label>Type
            <select value={coupon.kind} onChange={(e) => setCoupon({ ...coupon, kind: e.target.value as CouponIn["kind"] })}>
              <option value="percent">Percent off</option><option value="flat">Rupees off</option>
            </select>
          </label>
          <label>{coupon.kind === "percent" ? "Percent" : "Rupees"}
            <input type="number" required min={1} max={coupon.kind === "percent" ? 100 : 100000} value={coupon.value} onChange={(e) => setCoupon({ ...coupon, value: e.target.value })} /></label>
          <label>Max discount ₹ (optional)<input type="number" min={1} value={coupon.max_discount_rupees} onChange={(e) => setCoupon({ ...coupon, max_discount_rupees: e.target.value })} /></label>
          <label>Min price ₹ (optional)<input type="number" min={1} value={coupon.min_order_rupees} onChange={(e) => setCoupon({ ...coupon, min_order_rupees: e.target.value })} /></label>
          <label>Uses allowed (optional)<input type="number" min={1} value={coupon.max_redemptions} onChange={(e) => setCoupon({ ...coupon, max_redemptions: e.target.value })} /></label>
          <label>Series
            <select value={coupon.series_slug} onChange={(e) => setCoupon({ ...coupon, series_slug: e.target.value })}>
              <option value="">Any series</option>
              {series.filter((s) => !s.is_free).map((s) => <option key={s.slug} value={s.slug}>{s.title}</option>)}
            </select>
          </label>
          <label>Last day (optional)<input type="date" value={coupon.valid_until} onChange={(e) => setCoupon({ ...coupon, valid_until: e.target.value })} /></label>
        </div>
        <p><button className="button small">Create coupon</button> <span className="muted small">Each student can use a coupon once. With a student filled in, nobody else can use it
          (they must have signed up). For a one-person discount: fill the student, choose the pack, Uses allowed 1, then Generate.</span></p>
      </form>
      {coupons.length > 0 && (
        <div className="table-wrap">
          <table>
            <thead><tr><th>Code</th><th>Discount</th><th>For</th><th>Used</th><th>Valid until</th><th></th></tr></thead>
            <tbody>
              {coupons.map((c) => (
                <tr key={c.id}>
                  <td><b>{c.code}</b> {!c.is_active && <span className="badge archived">Off</span>}</td>
                  <td>{c.kind === "percent" ? `${c.value}%` : rupees(c.value)}
                    {c.max_discount_paise != null && <div className="muted small">up to {rupees(c.max_discount_paise)}</div>}
                    {c.min_order_paise != null && <div className="muted small">min {rupees(c.min_order_paise)}</div>}</td>
                  <td>{seriesTitle(c.series_slug)}{c.student && <div className="muted small">only {c.student}</div>}</td>
                  <td>{c.redemptions}{c.max_redemptions != null && ` / ${c.max_redemptions}`}</td>
                  <td>{c.valid_until ? dateIN(c.valid_until) : "No end"}</td>
                  <td><button className="link" onClick={() => toggleCoupon(c)}>{c.is_active ? "Switch off" : "Switch on"}</button></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <h2>Student access</h2>
      <form className="card form compact" onSubmit={giveAccess}>
        <div className="grid three tight">
          <label>Student's email or mobile<input required value={grant.identifier} onChange={(e) => setGrant({ ...grant, identifier: e.target.value })} /></label>
          <label>Series
            <select required value={grant.series_slug} onChange={(e) => setGrant({ ...grant, series_slug: e.target.value })}>
              {series.map((s) => <option key={s.slug} value={s.slug}>{s.title}{s.is_active ? "" : " (not on sale)"}</option>)}
              {series.length > 1 && <option value={ALL_PACKS}>All packs: every test (for testers)</option>}
            </select>
          </label>
          <label>Days<input type="number" min={1} max={1095} required value={grant.days} onChange={(e) => setGrant({ ...grant, days: e.target.value })} /></label>
        </div>
        <label>Reason (kept in the audit log)<input maxLength={300} value={grant.note} onChange={(e) => setGrant({ ...grant, note: e.target.value })} placeholder="e.g. paid by bank transfer, scholarship" /></label>
        <p><button className="button small" disabled={series.length === 0}>Give access</button> <span className="muted small">If the student already has access, the days are added to it. Access given here also works for packs not on sale.</span></p>
      </form>
      {access.length > 0 && (
        <div className="table-wrap">
          <table>
            <thead><tr><th>Student</th><th>Series</th><th>How</th><th>Valid</th><th></th></tr></thead>
            <tbody>
              {access.map((a) => (
                <tr key={`${a.user_id}-${a.series_slug}`}>
                  <td>{a.user_name ?? "—"}<div className="muted small">{a.user_email}</div></td>
                  <td>{a.series_title}</td>
                  <td>{SOURCE_LABEL[a.source]}{a.note && <div className="muted small">{a.note}</div>}</td>
                  <td>{dateIN(a.valid_from)} – {dateIN(a.valid_until)} {a.active ? <span className="badge ok">Active</span> : <span className="badge archived">Ended</span>}</td>
                  <td>{a.active && <button className="link danger-text" onClick={() => revoke(a)}>End access</button>}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}

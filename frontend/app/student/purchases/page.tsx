"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ApiError } from "@/lib/auth";
import {
  dateIN, daysLeft, noEndShown, ORDER_LABEL, rupees, series as api, SOURCE_LABEL, type MyAccess, type Order,
} from "@/lib/series";
import { useRequireUser } from "@/lib/useUser";

export default function Purchases() {
  const { user } = useRequireUser();
  const [access, setAccess] = useState<MyAccess[] | null>(null);
  const [orders, setOrders] = useState<Order[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!user) return;
    const fail = (err: unknown) => setError(err instanceof ApiError ? err.message : "Could not load your purchases.");
    api.myAccess().then(setAccess).catch(fail);
    api.myOrders().then(setOrders).catch(fail);
  }, [user]);

  if (error) return <p className="error">{error}</p>;
  if (!access || !orders) return <p className="muted">Loading…</p>;

  return (
    <>
      <p className="muted breadcrumb"><Link href="/student">Dashboard</Link> › My purchases</p>
      <h1>My test series and purchases</h1>

      <h2>Access</h2>
      {access.length === 0 ? (
        <div className="card"><p>You have no test series yet. <Link href="/series">Browse test series</Link></p></div>
      ) : (
        <div className="grid">
          {access.map((a) => (
            <div className="card" key={a.series_slug}>
              <div className="row-between">
                <span className="badge">{a.exam_name}</span>
                {a.active
                  ? <span className={`badge ${daysLeft(a.valid_until) <= 7 ? "warn" : "ok"}`}>{noEndShown(a) ? "Active" : `${daysLeft(a.valid_until)} days left`}</span>
                  : <span className="badge archived">Expired</span>}
              </div>
              <h3><Link href={`/series/${a.series_slug}`}>{a.series_title}</Link></h3>
              <div className="muted small">
                {SOURCE_LABEL[a.source]}{!noEndShown(a) && <> · {dateIN(a.valid_from)} to {dateIN(a.valid_until)}</>}
              </div>
              {(!a.active || daysLeft(a.valid_until) <= 7) && (
                <p><Link className="button small" href={`/series/${a.series_slug}`}>{a.active ? "Extend" : "Renew"}</Link></p>
              )}
            </div>
          ))}
        </div>
      )}

      <h2>Payment history</h2>
      {orders.length === 0 ? <p className="muted">No payments yet.</p> : (
        <div className="table-wrap">
          <table>
            <thead><tr><th>Date</th><th>Test series</th><th>Amount</th><th>Status</th><th>Payment ID</th></tr></thead>
            <tbody>
              {orders.map((o) => (
                <tr key={o.order_id}>
                  <td>{dateIN(o.paid_at ?? o.created_at)}</td>
                  <td>{o.series_title}{o.validity_days && <div className="muted small">{o.validity_days} days</div>}</td>
                  <td>
                    {rupees(o.amount_paise)}
                    {o.discount_paise > 0 && <div className="muted small">{rupees(o.list_price_paise)} − {o.coupon_code} {rupees(o.discount_paise)}</div>}
                  </td>
                  <td>
                    <span className={`badge ${o.status === "paid" ? "ok" : o.status === "created" ? "" : "archived"}`}>{ORDER_LABEL[o.status]}</span>
                    {o.failure_reason && <div className="muted small">{o.failure_reason}</div>}
                  </td>
                  <td className="small">{o.payment_id ?? "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <p className="small muted">
        Money taken but no access? It is usually confirmed within a few minutes automatically. If not, write to us with the
        payment ID from your bank or UPI app.
      </p>
    </>
  );
}

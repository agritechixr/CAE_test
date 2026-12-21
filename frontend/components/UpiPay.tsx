"use client";

/**
 * Pay by UPI (manual): a QR for the owner's UPI ID with the amount filled in, the ID to copy, and a form where the
 * student sends the 12-digit UPI reference number. The owner checks the bank app and gives access in Admin > Sales.
 */
import QRCode from "qrcode";
import { useEffect, useState } from "react";
import { ApiError, type User } from "@/lib/auth";
import { rupees, series as api } from "@/lib/series";

type Props = { slug: string; title: string; upiId: string; upiName?: string | null; amountPaise: number; user: User };

export default function UpiPay({ slug, title, upiId, upiName, amountPaise, user }: Props) {
  const amount = (amountPaise / 100).toFixed(2);
  const link = `upi://pay?${new URLSearchParams({
    pa: upiId, ...(upiName ? { pn: upiName } : {}), am: amount, cu: "INR", tn: `AgriEngg ${title}`.slice(0, 40),
  }).toString().replace(/\+/g, "%20").replace(/%40/g, "@")}`;
  const [qr, setQr] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const [utr, setUtr] = useState("");
  const [phone, setPhone] = useState(/^[6-9][0-9]{9}$/.test(user.phone) ? user.phone : "");
  const [busy, setBusy] = useState(false);
  const [sent, setSent] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    QRCode.toDataURL(link, { width: 240, margin: 1, errorCorrectionLevel: "M" }).then(setQr).catch(() => setQr(null));
  }, [link]);

  async function copy() {
    try {
      await navigator.clipboard.writeText(upiId);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch { /* the ID is shown as text anyway */ }
  }

  async function send(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const r = await api.upiClaim(slug, { utr, phone, amount_rupees: Math.round(amountPaise / 100) });
      setSent(r.message);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not send. Please try again.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="upi-pay">
      <h3>Pay {rupees(amountPaise)} by UPI</h3>
      <div className="upi-grid">
        <div className="upi-qr">
          {qr ? <img src={qr} width={200} height={200} alt={`UPI QR code to pay ${rupees(amountPaise)}`} />
            : <div className="upi-qr-empty muted small">QR loading…</div>}
          <a className="button small upi-app" href={link}>Open UPI app</a>
        </div>
        <ol className="upi-steps">
          <li>Scan the QR with any UPI app (Google Pay, PhonePe, Paytm, BHIM), or on your phone tap <b>Open UPI app</b>.
            The amount <b>{rupees(amountPaise)}</b> is filled in.</li>
          <li>Or pay to the UPI ID{upiName ? <> of <b>{upiName}</b></> : null}:{" "}
            <code className="upi-id">{upiId}</code>{" "}
            <button type="button" className="button secondary small" onClick={copy}>{copied ? "Copied" : "Copy"}</button></li>
          <li>After paying, enter the 12-digit <b>UPI reference number</b> (UTR / UPI Ref No.) shown in your payment app below.</li>
        </ol>
      </div>
      {sent ? <p className="ok-text" role="status">{sent}</p> : (
        <form className="upi-form" onSubmit={send}>
          <label>UPI reference number
            <input required inputMode="numeric" pattern="[0-9]{12}" maxLength={12} placeholder="12 digits"
                   value={utr} onChange={(e) => setUtr(e.target.value.replace(/\D/g, ""))} /></label>
          <label>Your mobile number
            <input required inputMode="numeric" pattern="[6-9][0-9]{9}" maxLength={10} placeholder="10 digits"
                   value={phone} onChange={(e) => setPhone(e.target.value.replace(/\D/g, ""))} /></label>
          <button className="button" disabled={busy}>{busy ? "Sending…" : "I have paid: send details"}</button>
        </form>
      )}
      {error && <p className="error" role="alert">{error}</p>}
      <p className="small muted">Your pack is unlocked for {user.email} after we check the payment, usually within a few
        hours. A coupon code is applied above before you pay.</p>
    </div>
  );
}

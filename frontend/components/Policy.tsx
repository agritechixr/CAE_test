import Link from "next/link";
import { connection } from "next/server";
import type { ReactNode } from "react";
import { WhatsAppLink, whatsappHelp } from "@/components/WhatsApp";

/** Contact and business details for the policy pages, from the server's environment (as in the footer):
 *  BUSINESS_NAME (legal name of the business or owner), CONTACT_EMAIL, CONTACT_PHONE, CONTACT_ADDRESS.
 *  Sample values are never shown. */
export async function siteDetails() {
  await connection();
  const real = (v?: string) => {
    const s = v?.trim();
    if (!s || /example\.(com|in|org)|your office address|your business name/i.test(s)) return undefined;
    const digits = s.replace(/\D/g, "").replace(/^91(?=\d{10}$)/, "");
    if (digits && /^0+$/.test(digits)) return undefined;
    return s;
  };
  return {
    business: real(process.env.BUSINESS_NAME),
    email: real(process.env.CONTACT_EMAIL),
    phone: real(process.env.CONTACT_PHONE),
    address: real(process.env.CONTACT_ADDRESS),
    hours: process.env.CONTACT_HOURS?.trim(),
  };
}

export const SITE = "AgriEngg Mock Tests";
export const DOMAIN = "agriengg-tests.in";
export const UPDATED = "18 December 2026";

export async function ContactBlock() {
  const d = await siteDetails();
  const whatsapp = whatsappHelp();
  if (!d.email && !whatsapp && !d.phone && !d.address) {
    return <p>Contact details will be published here shortly. Until then, use the contact options in the site footer.</p>;
  }
  return (
    <ul>
      {d.business && <li><b>{d.business}</b></li>}
      {d.email && <li>Email: <a href={`mailto:${d.email}`}>{d.email}</a></li>}
      {whatsapp && <li>WhatsApp (messages only): <WhatsAppLink to={whatsapp} size={18} /></li>}
      {d.phone && <li>Phone: {d.phone}</li>}
      {d.address && <li>Address: {d.address}</li>}
      {d.hours && <li className="muted">{d.hours}</li>}
    </ul>
  );
}

export function PolicyPage({ title, children }: { title: string; children: ReactNode }) {
  return (
    <article className="policy">
      <p className="muted breadcrumb"><Link href="/">Home</Link> › {title}</p>
      <h1>{title}</h1>
      <p className="muted small">Last updated: {UPDATED}</p>
      {children}
      <hr />
      <p className="muted small">
        See also: <Link href="/terms">Terms of use</Link> · <Link href="/privacy">Privacy policy</Link> ·{" "}
        <Link href="/refund-policy">Refund and cancellation</Link> · <Link href="/contact">Contact us</Link>
      </p>
    </article>
  );
}

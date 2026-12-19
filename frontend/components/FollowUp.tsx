import { offerText, type PersonRow } from "@/lib/owner";

/** WhatsApp / call / email buttons with a ready offer message. */
export default function FollowUp({ p }: { p: Pick<PersonRow, "name" | "phone" | "email" | "unpaid_checkouts"> }) {
  const text = offerText(p);
  return (
    <span className="followup">
      <a className="button small" href={`https://wa.me/91${p.phone}?text=${encodeURIComponent(text)}`}
         target="_blank" rel="noopener noreferrer">WhatsApp</a>
      <a className="button secondary small" href={`tel:+91${p.phone}`}>Call</a>
      <a className="button secondary small"
         href={`mailto:${p.email}?subject=${encodeURIComponent("A special offer from AgriEngg Mock Tests")}&body=${encodeURIComponent(text)}`}>Email</a>
    </span>
  );
}

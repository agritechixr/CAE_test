import ReadyMessage from "@/components/ReadyMessage";
import { feedbackText, offerText, type PersonRow } from "@/lib/owner";

/** WhatsApp and call buttons, a feedback request for those who took a test, and Email with the ready messages. */
export default function FollowUp({ p }: { p: PersonRow }) {
  const text = offerText(p);
  return (
    <span className="followup">
      <a className="button small" href={`https://wa.me/91${p.phone}?text=${encodeURIComponent(text)}`}
         target="_blank" rel="noopener noreferrer">WhatsApp</a>
      {p.tests_started > 0 && (
        <a className="button secondary small" href={`https://wa.me/91${p.phone}?text=${encodeURIComponent(feedbackText(p))}`}
           target="_blank" rel="noopener noreferrer" title="Open WhatsApp with a short message asking for their feedback">Ask feedback</a>
      )}
      <a className="button secondary small" href={`tel:+91${p.phone}`}>Call</a>
      <ReadyMessage to={p} />
    </span>
  );
}

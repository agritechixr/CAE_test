// Home page: the latest exam notifications from official websites, as approved by an admin. Always shown.
import Icon from "@/components/Icon";
import type { PublicNotice } from "@/lib/api";
import Link from "next/link";
import NotifyButton from "@/components/NotifyButton";
import { EXAM_LABELS, noticePath } from "@/lib/notices";

const date = (iso: string) =>
  new Date(`${iso}T00:00:00`).toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" });

export default function ExamNotices({ notices }: { notices: PublicNotice[] }) {
  return (
    <section id="notices" className="home-section exam-notices" aria-labelledby="exam-notices-title">
      <h2 id="exam-notices-title"><Icon name="megaphone" size={22} className="accent" /> Latest exam notifications</h2>
      {notices.length === 0 ? (
        <p className="card notice-empty muted">No new notifications right now. New exam dates, forms and results from
          the official websites appear here.</p>
      ) : (
      <ul className="card notice-list">
        {notices.map((n) => (
          <li key={n.id}>
            {n.exam_code && <span className="notice-exam">{EXAM_LABELS[n.exam_code] ?? n.exam_code}</span>}
            <Link href={noticePath(n)}>{n.title}</Link>
            {n.published_on && <span className="muted small"> · {date(n.published_on)}</span>}
          </li>
        ))}
      </ul>
      )}
      <p className="muted small">From the official exam websites. Always check the official notice before you apply.{" "}
        <Link href="/notices">All notifications →</Link></p>
      <NotifyButton compact />
    </section>
  );
}

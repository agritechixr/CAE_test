import type { Metadata } from "next";
import Link from "next/link";
import Icon from "@/components/Icon";
import { api } from "@/lib/api";
import { EXAM_LABELS, noticeDate, noticePath } from "@/lib/notices";

export const dynamic = "force-dynamic";
export const metadata: Metadata = {
  title: "Exam notifications",
  description: "Latest official notifications for GATE AG, ICAR, BPSC, RPSC, UPPSC and CWC Agricultural Engineering exams: dates, forms, admit cards and results, with links to the official notices.",
};

/** Every approved exam notification, newest first, optionally for one exam (?exam=GATE_AG). */
export default async function NoticesPage({ searchParams }: { searchParams: Promise<{ exam?: string }> }) {
  const exam = (await searchParams).exam?.toUpperCase();
  const notices = await api.allNotices(exam && EXAM_LABELS[exam] ? exam : undefined).catch(() => []);
  const exams = Object.entries(EXAM_LABELS).filter(([c]) => !["STATE_AE", "UPSC_IES"].includes(c));
  return (
    <>
      <div className="list-head">
        <h1><Icon name="megaphone" size={28} className="accent" /> Exam notifications</h1>
        <p className="muted">Exam dates, application forms, admit cards and results from the official websites of
          Agricultural Engineering exams. Always read the official notice before you apply.</p>
      </div>
      <nav className="notice-filter" aria-label="Filter by exam">
        <Link href="/notices" className={!exam ? "active" : undefined}>All</Link>
        {exams.map(([c, label]) => <Link key={c} href={`/notices?exam=${c}`} className={exam === c ? "active" : undefined}>{label}</Link>)}
      </nav>
      {notices.length === 0 ? <p className="muted">No notifications here yet.</p> : (
        <ul className="card notice-list">
          {notices.map((n) => (
            <li key={n.id}>
              {n.exam_code && <span className="notice-exam">{EXAM_LABELS[n.exam_code] ?? n.exam_code}</span>}
              <Link href={noticePath(n)}>{n.title}</Link>
              {n.published_on && <span className="muted small"> · {noticeDate(n.published_on)}</span>}
            </li>
          ))}
        </ul>
      )}
    </>
  );
}

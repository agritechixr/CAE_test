import type { Metadata } from "next";
import Link from "next/link";
import ExamAbout from "@/components/ExamAbout";
import Icon from "@/components/Icon";
import { applyState, examAbout } from "@/lib/examabout";
import { loadExams } from "@/lib/examinfo";

export const dynamic = "force-dynamic";
export const metadata: Metadata = {
  title: "Exam info: eligibility, seats and dates",
  description: "Who can apply, number of seats, age limit, last date and official website for GATE AG, ICAR T-3/T-4, BPSC AE, UPSSSC JE, MPESB Sub Engineer, NSC Diploma Trainee and OICL AO (Agriculture Specialist).",
};

/** Exam info: every exam's "About this exam" box on one page, those still open for applications first. */
export default async function ExamInfoPage() {
  const data = await loadExams(false);
  const known = (data?.exams ?? []).flatMap((e) => { const a = examAbout(e.code); return a ? [{ e, a }] : []; });
  const full = known.filter(({ a }) => a.rows);
  const open = full.filter(({ a }) => applyState(a)?.open);
  const closed = full.filter(({ a }) => !applyState(a)?.open);
  const linkOnly = known.filter(({ a }) => !a.rows);
  const boxes = (list: typeof known) => list.map(({ e }) => (
    <ExamAbout key={e.code} code={e.code} title={e.short_name} name={e.name} practise={`/mock-tests/${e.code}`} />
  ));
  return (
    <>
      <div className="list-head">
        <h1><Icon name="info" size={28} className="accent" /> Exam info</h1>
        <p className="muted">Who can apply, how many seats, age limit and dates of each exam, with its official website. For new notices see <Link href="/notices">Exam notifications →</Link></p>
      </div>
      {!data && <div className="notice">The exams could not be loaded just now. Please refresh the page in a minute.</div>}
      {open.length > 0 && <><div className="tiles-head"><h2>You can apply now</h2></div>{boxes(open)}</>}
      {closed.length > 0 && <><div className="tiles-head"><h2>Applications closed: exam coming up</h2></div>{boxes(closed)}</>}
      {linkOnly.length > 0 && (
        <>
          <div className="tiles-head"><h2>Other exams: official websites</h2></div>
          <ul className="exam-info-links card">
            {linkOnly.map(({ e, a }) => (
              <li key={e.code}><strong>{e.short_name}</strong> <a href={a.site.url} target="_blank" rel="noopener noreferrer">{a.site.name} ↗</a></li>
            ))}
          </ul>
        </>
      )}
    </>
  );
}

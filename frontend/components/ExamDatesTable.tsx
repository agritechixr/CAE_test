import Link from "next/link";
import { examDates } from "@/lib/examabout";

const VISIBLE = 4; // rows seen without scrolling (the heights are in globals.css)

/** Home page: last date to apply and exam date of each exam, for the exams whose notices we have read. */
export default function ExamDatesTable({ names }: { names: Record<string, string> }) {
  const rows = examDates().filter((r) => names[r.code]);
  if (rows.length === 0) return null;
  return (
    <section className="home-dates" aria-label="Exam dates">
      <div className={rows.length > VISIBLE ? "home-dates-scroll" : undefined} tabIndex={rows.length > VISIBLE ? 0 : undefined}
        role="region" aria-label="Exam dates table">
      <table className="table">
        <thead><tr><th>Exam</th><th>Last date to apply</th><th>Exam date</th></tr></thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.code}>
              <td><Link href={`/mock-tests/${r.code}`}><b>{names[r.code]}</b></Link></td>
              <td>{r.open ? <b className="date-open">{r.applyBy}</b> : <span className="muted">Completed</span>}</td>
              <td>{r.exam}</td>
            </tr>
          ))}
        </tbody>
      </table>
      </div>
      {rows.length > VISIBLE && <p className="small home-dates-more">↓ Scroll inside the table to see all {rows.length} exams</p>}
      <p className="muted small">Dates can change: check the official website before you apply. <Link href="/exam-info">Who can apply, seats and official links →</Link></p>
    </section>
  );
}

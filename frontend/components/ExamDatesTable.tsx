import Link from "next/link";
import { examDates } from "@/lib/examabout";

/** Home page: last date to apply and exam date of each exam, for the exams whose notices we have read. */
export default function ExamDatesTable({ names }: { names: Record<string, string> }) {
  const rows = examDates().filter((r) => names[r.code]);
  if (rows.length === 0) return null;
  return (
    <section className="home-dates" aria-label="Exam dates">
      <table className="table">
        <thead><tr><th>Exam</th><th>Last date to apply</th><th>Exam date</th></tr></thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.code}>
              <td><Link href={`/mock-tests/${r.code}`}><b>{names[r.code]}</b></Link></td>
              <td>{r.open ? <b className="date-open">{r.applyBy}</b> : <span className="muted">Completed</span>}</td>
              <td>{r.over ? <span className="muted">Completed</span> : r.exam}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="muted small">Dates can change: check the official website before you apply. <Link href="/exam-info">Who can apply, seats and official links →</Link></p>
    </section>
  );
}

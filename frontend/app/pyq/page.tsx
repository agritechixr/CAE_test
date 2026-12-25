import type { Metadata } from "next";
import Link from "next/link";
import Icon from "@/components/Icon";
import { pyq } from "@/lib/free";

export const dynamic = "force-dynamic";
export const metadata: Metadata = {
  title: "Previous-year questions with answers and solutions",
  description: "Every previous-year question of GATE AG, ICAR PG (Agricultural Engineering), BPSC AE and RPSC AAE, one page per question, with the answer and a worked solution.",
  alternates: { canonical: "/pyq" },
};

/** Every exam and year with previous-year questions; each year lists its questions, each with its own page. */
export default async function PyqIndex() {
  const exams = await pyq.exams().catch(() => null);
  return (
    <>
      <div className="list-head">
        <h1><Icon name="scroll" size={28} className="accent" /> Previous-year questions with answers</h1>
        <p className="muted">Each question on its own page with the answer and, where written, a worked solution. To take a
          whole paper as a timed test with your rank, see <Link href="/papers">Previous-year papers</Link>.</p>
      </div>
      {!exams ? <div className="notice">Could not load the questions just now. Please refresh in a minute.</div> : exams.map((e) => (
        <section key={e.code} className="card pyq-exam">
          <h2>{e.short_name} <span className="muted small">{e.name}</span></h2>
          <ul className="pyq-years">
            {e.years.map((y) => (
              <li key={y.year}><Link href={`/pyq/${e.code}/${y.year}`}><b>{y.year}</b> <span className="muted small">{y.count} questions</span></Link></li>
            ))}
          </ul>
        </section>
      ))}
    </>
  );
}

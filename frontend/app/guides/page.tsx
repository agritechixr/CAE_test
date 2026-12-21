import type { Metadata } from "next";
import Link from "next/link";
import ExamArt from "@/components/ExamArt";
import Icon from "@/components/Icon";
import { loadExams } from "@/lib/examinfo";

export const dynamic = "force-dynamic";
export const metadata: Metadata = {
  title: "Exam preparation guides",
  description: "Syllabus, exam pattern and a study plan for GATE AG, ICAR PG, BPSC AE, RPSC AAE, UPPSC AE, CWC Assistant Manager and ICAR T-3/T-4.",
};

/** One preparation guide per exam. */
export default async function GuidesPage() {
  const data = await loadExams(false);
  const exams = (data?.exams ?? []).filter((e) => e.subjects.length > 0);
  return (
    <>
      <div className="list-head">
        <h1><Icon name="book" size={28} className="accent" /> Preparation guides</h1>
        <p className="muted">For each exam: the pattern and marking, the syllabus at a glance, a five-step study plan
          and answers to common questions.</p>
      </div>
      <div className="xc-grid">
        {exams.map((e) => (
          <Link key={e.code} href={`/guides/${e.code}`} className="xc-card">
            <span className="xc-art"><ExamArt code={e.code} label="" /><b>{e.short_name}</b></span>
            <span className="xc-body">
              <span className="xc-name">{e.short_name} syllabus, exam pattern and preparation guide</span>
              <span className="xc-foot"><span /><span className="xc-open">Read the guide →</span></span>
            </span>
          </Link>
        ))}
      </div>
    </>
  );
}

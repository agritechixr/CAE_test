import type { Metadata } from "next";
import { redirect } from "next/navigation";
import Link from "next/link";
import Icon from "@/components/Icon";
import SyllabusBrowser from "@/components/SyllabusBrowser";
import { loadExams, pickExam } from "@/lib/examinfo";

export const dynamic = "force-dynamic";
export const metadata: Metadata = { title: "Agricultural Engineering exam syllabus and pattern", description: "Official syllabus and exam pattern of every Agricultural Engineering exam: GATE AG, ICAR PG, BPSC AE, UPPSC AE, RPSC AAE, CWC Assistant Manager and ICAR Technical Assistant (T-3/T-4)." };

/** Syllabus: one card per exam (each opens /syllabus/CODE), and a search across every exam's topics. */
export default async function SyllabusPage({ searchParams }: { searchParams: Promise<{ exam?: string }> }) {
  const data = await loadExams(false);
  const asked = data ? pickExam(data.exams, (await searchParams).exam) : null;
  if (asked) redirect(`/syllabus/${asked}`); // old links (?exam=GATE_AG) go to the exam's page

  return (
    <>
      <div className="list-head">
        <h1><Icon name="book" size={28} className="accent" /> Syllabus</h1>
        <p className="muted">The official syllabus of each exam, subject by subject. Choose an exam to see its syllabus, or search a topic. <Link href="/mock-tests">Go to mock tests →</Link></p>
      </div>
      {!data ? (
        <div className="notice">The syllabus could not be loaded just now. Please refresh the page in a minute.</div>
      ) : (
        <SyllabusBrowser exams={data.exams} />
      )}
    </>
  );
}

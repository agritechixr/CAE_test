import type { Metadata } from "next";
import { redirect } from "next/navigation";
import ExamCards, { type ExamCardItem } from "@/components/ExamCards";
import { byYear } from "@/components/ExamPapers";
import Link from "next/link";
import Icon from "@/components/Icon";
import { loadExams, pickExam } from "@/lib/examinfo";

export const dynamic = "force-dynamic";
export const metadata: Metadata = { title: "Agricultural Engineering previous-year papers with solutions", description: "Previous-year question papers of GATE AG, ICAR PG, BPSC AE, UPPSC AE, RPSC AAE and CWC as online tests, with answers and explanations." };

const span = (years: number[]) => {
  const lo = Math.min(...years), hi = Math.max(...years);
  return lo === hi ? `${lo}` : `${lo}–${hi}`;
};

/** One card per exam; a card opens that exam's papers on their own page (/papers/GATE_AG). */
export default async function PapersPage({ searchParams }: { searchParams: Promise<{ exam?: string }> }) {
  const data = await loadExams();
  const asked = data ? pickExam(data.exams, (await searchParams).exam) : null;
  if (asked) redirect(`/papers/${asked}`); // old links (?exam=GATE_AG) go to the exam's page

  const items: ExamCardItem[] = (data?.exams ?? []).map((e) => {
    const papers = byYear(data!.tests.filter((t) => t.exam_code === e.code));
    const years = papers.map((t) => t.pyq_year ?? 0).filter(Boolean);
    return {
      code: e.code,
      category: e.category,
      short: e.short_name,
      name: e.name,
      empty: papers.length === 0,
      chips: [[papers.length, papers.length === 1 ? "Paper" : "Papers"], [years.length ? span(years) : "", ""],
        [papers.filter((t) => t.is_free).length, "Free"]],
      packSlug: papers.flatMap((t) => t.unlock_with).find((p) => !p.is_free)?.slug ?? null,
    };
  });

  return (
    <>
      <div className="list-head">
        <h1><Icon name="scroll" size={28} className="accent" /> Previous-year papers</h1>
        <p className="muted">
          Real past papers as timed tests in the exam&apos;s own pattern, with answers and worked solutions.
          Choose your exam. Looking for one question&apos;s answer? <Link href="/pyq">Every question with its answer →</Link>
        </p>
      </div>
      {!data ? (
        <div className="notice">Papers could not be loaded just now. Please refresh the page in a minute.</div>
      ) : (
        <ExamCards items={items} base="/papers" action="View papers" />
      )}
    </>
  );
}

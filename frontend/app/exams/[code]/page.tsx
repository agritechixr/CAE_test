import type { Metadata } from "next";
import { ContinueChip } from "@/components/LastVisit";
import { ChoiceTiles, FlowHead, PaperHub } from "@/components/PaperPages";
import { TestRow } from "@/components/PublicTests";
import { api } from "@/lib/api";
import { loadExam } from "@/lib/examinfo";
import { loadFlow, onlyPaper, testsOf } from "@/lib/paperflow";
import { rupees } from "@/lib/series";
import { examYear, SITE_NAME, SITE_URL } from "@/lib/site";

export const dynamic = "force-dynamic";

export async function generateMetadata({ params }: { params: Promise<{ code: string }> }): Promise<Metadata> {
  const data = await loadExam((await params).code, false);
  if (!data) return { title: "Exam not found" };
  const e = data.exam;
  const title = `${e.short_name} ${examYear()}: syllabus, exam pattern, previous-year papers and mock tests`;
  const description = `${e.name}: syllabus topic by topic, exam pattern, previous-year papers, full-length mock tests `
    + "and chapter-wise tests with answers, explanations, rank and percentile. Start with a free test.";
  const url = `${SITE_URL}/exams/${encodeURIComponent(e.code)}`;
  return { title, description, alternates: { canonical: url }, openGraph: { title, description, url, type: "website" } };
}

/** Steps 2–3 of every exam: choose the paper (and group); an exam with one paper opens its Syllabus / Tests at once. */
export default async function ExamPage({ params }: { params: Promise<{ code: string }> }) {
  const flow = await loadFlow((await params).code);
  const { exam, tests } = flow;
  const packs = (await api.packs().catch(() => [])).filter((p) => p.exam_code === exam.code);
  const free = tests.filter((t) => t.is_free).slice(0, 6);
  const jsonLd = {
    "@context": "https://schema.org", "@type": "Course",
    name: `${exam.name}: mock tests and previous-year papers`,
    description: `Online mock tests, previous-year papers and chapter tests for ${exam.name}.`,
    url: `${SITE_URL}/exams/${encodeURIComponent(exam.code)}`,
    provider: { "@type": "Organization", name: SITE_NAME, url: SITE_URL }, inLanguage: "en-IN",
    ...(packs[0] ? { offers: { "@type": "Offer", category: "Paid", priceCurrency: "INR",
                                price: ((packs[0].offer_price_paise ?? packs[0].price_paise) / 100).toFixed(0) } } : {}),
    hasCourseInstance: { "@type": "CourseInstance", courseMode: "online", courseWorkload: "PT2H" },
  };
  return (
    <>
      <FlowHead flow={flow} />
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd).replace(/</g, "\\u003c") }} />
      {onlyPaper(flow) ? (
        <PaperHub flow={flow} paper={flow.papers[0]} tests={testsOf(flow.papers[0], flow)} />
      ) : flow.papers.length === 0 ? (
        <p className="muted">The pattern and syllabus of {exam.short_name} are being added.</p>
      ) : (
        <>
          <ContinueChip code={exam.code} />
          <div className="tiles-head"><h2>Choose your paper</h2></div>
          <p className="muted">Each paper has its own syllabus and tests.</p>
          <ChoiceTiles flow={flow} />
        </>
      )}
      {free.length > 0 && (
        <section className="exam-start card">
          <h2>Free tests</h2>
          <p className="muted">No payment needed, just sign in.</p>
          <ul className="paper-list">{free.map((t) => <TestRow key={t.slug} t={t} label={t.title} />)}</ul>
          {packs[0] && <p className="small">All {exam.short_name} tests: <a href={`/series/${packs[0].slug}`}>{packs[0].title} · {rupees(packs[0].offer_price_paise ?? packs[0].price_paise)}</a></p>}
        </section>
      )}
    </>
  );
}

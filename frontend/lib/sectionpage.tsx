/** The pages behind an exam's two tabs, Syllabus (/syllabus/CODE) and Mock tests (/mock-tests/CODE): choose a paper
 *  and land straight on its syllabus or its tests. An exam with one paper skips the choice. */
import Link from "next/link";
import { permanentRedirect, redirect } from "next/navigation";
import ExamHead from "@/components/ExamHead";
import { ContinueChip } from "@/components/LastVisit";
import { SectionPapers } from "@/components/PaperPages";
import { TestRow } from "@/components/PublicTests";
import { api } from "@/lib/api";
import { legacyTarget, loadFlow, onlyPaper, paperPath, sectionExamPath } from "@/lib/paperflow";
import { rupees } from "@/lib/series";
import { SITE_NAME, SITE_URL } from "@/lib/site";

export async function SectionExam({ code, g, section }: { code: string; g?: string; section: "syllabus" | "tests" }) {
  if (g) permanentRedirect(await legacyTarget(code, { g, section })); // old links with ?g=<group>
  const flow = await loadFlow(code);
  const { exam } = flow;
  if (onlyPaper(flow)) redirect(`${paperPath(exam.code, flow.papers[0].key)}/${section}`);
  const syllabus = section === "syllabus";
  const other = sectionExamPath(exam.code, syllabus ? "tests" : "syllabus");
  const packs = syllabus ? [] : (await api.packs().catch(() => [])).filter((p) => p.exam_code === exam.code);
  const free = syllabus ? [] : flow.tests.filter((t) => t.is_free).slice(0, 6);
  const jsonLd = syllabus ? null : {
    "@context": "https://schema.org", "@type": "Course",
    name: `${exam.name}: mock tests and previous-year papers`,
    description: `Online mock tests, previous-year papers and chapter tests for ${exam.name}.`,
    url: `${SITE_URL}${sectionExamPath(exam.code, "tests")}`,
    provider: { "@type": "Organization", name: SITE_NAME, url: SITE_URL }, inLanguage: "en-IN",
    ...(packs[0] ? { offers: { "@type": "Offer", category: "Paid", priceCurrency: "INR",
                                price: ((packs[0].offer_price_paise ?? packs[0].price_paise) / 100).toFixed(0) } } : {}),
    hasCourseInstance: { "@type": "CourseInstance", courseMode: "online", courseWorkload: "PT2H" },
  };
  return (
    <>
      <ExamHead exam={exam} section={section} backLabel="Exams" back="/exams" />
      {jsonLd && <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd).replace(/</g, "\\u003c") }} />}
      {flow.papers.length === 0 ? (
        <p className="muted">The pattern and syllabus of {exam.short_name} are being added.</p>
      ) : (
        <>
          <ContinueChip code={exam.code} />
          <div className="tiles-head"><h2>{syllabus ? "Syllabus: choose your paper" : "Mock tests: choose your paper"}</h2></div>
          <p className="muted">
            {syllabus ? "Each paper's syllabus, topic by topic, with the exam pattern on top." : "Previous-year papers, full mocks and chapter-wise tests for each paper."}{" "}
            <Link href={other}>{syllabus ? "Go to mock tests →" : "See the syllabus →"}</Link>
          </p>
          <SectionPapers flow={flow} section={section} />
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

/** The pages behind an exam's two tabs, Syllabus (/syllabus/CODE) and Mock tests (/mock-tests/CODE): choose a paper
 *  for its syllabus, or a kind of test (full mocks, chapter-wise, previous-year papers), whose page lists the tests
 *  under each paper. An exam with one paper skips this step. */
import Link from "next/link";
import { notFound, permanentRedirect, redirect } from "next/navigation";
import ExamHead from "@/components/ExamHead";
import { MockList, PaperList } from "@/components/ExamTestPages";
import { PrevNext, Tiles } from "@/components/ExamNav";
import { ContinueChip, Progress } from "@/components/LastVisit";
import { TestRow } from "@/components/PublicTests";
import { FlowHead, FlowLinks, KindTiles, SectionPapers } from "@/components/PaperPages";
import { api } from "@/lib/api";
import { areasOf, byPaper, KINDS, legacyTarget, loadFlow, onlyPaper, type PaperGroup, paperMark, paperPath, plural, sectionExamPath, shortPaper, testsOf } from "@/lib/paperflow";
import { rupees } from "@/lib/series";
import { natural } from "@/lib/testnames";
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
          <div className="tiles-head"><h2>{syllabus ? "Syllabus: choose your paper" : "What do you want to practise?"}</h2></div>
          <p className="muted">
            {syllabus ? "Each paper's syllabus, topic by topic, with the exam pattern on top." : "Next, choose your paper."}{" "}
            <Link href={other}>{syllabus ? "Go to mock tests →" : "See the syllabus →"}</Link>
          </p>
          {syllabus ? <SectionPapers flow={flow} /> : <KindTiles flow={flow} />}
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

/** /mock-tests/CODE/full, /chapter and /pyq: a square for each paper. A paper's full mocks and previous-year papers
 *  open at …/full/PAPER; its chapter tests at the paper's own chapter page. One paper only: its tests at once. */
export async function KindPage({ code, g, kind, group }: { code: string; g?: string; kind: "full" | "chapter" | "pyq"; group?: string }) {
  const flow = await loadFlow(code);
  if (g || onlyPaper(flow)) permanentRedirect(await legacyTarget(code, { g, section: kind })); // old links, one-paper exams
  const { exam } = flow;
  const { title, pick } = KINDS[kind];
  const home = `${sectionExamPath(exam.code, "tests")}/${kind}`;
  const groups: PaperGroup[] = kind === "chapter"
    ? flow.papers.map((p) => ({ key: p.key, name: p.head ? `${p.head.name}: ${p.name}` : p.name, note: p.kind, paper: p,
                                tests: areasOf(p, testsOf(p, flow)).flatMap((a) => a.tests) })).filter((x) => x.tests.length)
    : byPaper(flow, flow.tests.filter(pick));
  const one = group ? groups.find((x) => x.key === group) : groups.length === 1 && kind !== "chapter" ? groups[0] : undefined;
  if (group && !one) notFound();
  if (one) {
    const i = groups.indexOf(one);
    const at = (x?: PaperGroup) => x && { href: `${home}/${x.key}`, label: shortPaper(x.name) };
    return (
      <>
        <FlowHead flow={flow} extra={group ? [{ label: title, href: home }, { label: shortPaper(one.name) }] : [{ label: title }]} />
        <div className="tiles-head"><h2>{group ? one.name : title}</h2><span className="muted small">{plural(one.tests.length, "test")}</span></div>
        {one.note && <p className="muted small">{one.note}</p>}
        <Progress slugs={one.tests.map((t) => t.slug)} />
        {kind === "full" ? <MockList tests={[...one.tests].sort(natural)} names={[exam.name, exam.short_name]} /> : <PaperList tests={one.tests} />}
        {group && <PrevNext prev={at(groups[i - 1])} next={at(groups[i + 1])} />}
      </>
    );
  }
  return (
    <>
      <FlowHead flow={flow} extra={[{ label: title }]} />
      <div className="tiles-head"><h2>{groups.length ? `${title}: choose your paper` : title}</h2></div>
      {groups.length === 0 && <p className="muted">None yet for this exam.</p>}
      <Tiles items={groups.map((x) => {
        const name = shortPaper(x.name);
        return { href: kind === "chapter" ? `${paperPath(exam.code, x.key)}/tests/chapter` : `${home}/${x.key}`, title: name,
                 mark: paperMark(name), note: x.note, meta: plural(x.tests.length, "test"),
                 badge: x.tests.some((t) => t.is_free) ? "Free" : undefined };
      })} />
      <FlowLinks links={[{ href: sectionExamPath(exam.code, "tests"), label: "Back" }]} />
    </>
  );
}

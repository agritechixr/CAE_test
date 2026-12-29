/** The pages of an exam in the menu's two parts, Syllabus (/syllabus/CODE) and Mock tests (/mock-tests/CODE): choose a paper
 *  for its syllabus, or a kind of test (full mocks, chapter-wise, previous-year papers), whose page lists the tests
 *  under each paper. An exam with one paper skips the step. */
import Link from "next/link";
import { notFound, permanentRedirect, redirect } from "next/navigation";
import ExamAbout from "@/components/ExamAbout";
import ExamHead from "@/components/ExamHead";
import { MockList, PaperList } from "@/components/ExamTestPages";
import GoTo from "@/components/GoTo";
import PackBox from "@/components/PackBox";
import { testCounts } from "@/components/ExamTests";
import { PrevNext, Tiles } from "@/components/ExamNav";
import { ContinueChip, Progress } from "@/components/LastVisit";
import { TestRow } from "@/components/PublicTests";
import { FlowHead, FlowLinks, KindTiles, PaperKeep, SectionPapers } from "@/components/PaperPages";
import { api } from "@/lib/api";
import { type Kind, KINDS, kindGroups, kindPath, legacyTarget, loadFlow, onlyPaper, type PaperGroup, paperMark, paperPath, plural, sectionExamPath, shortPaper } from "@/lib/paperflow";
import { natural, paperLabel, shortTitle } from "@/lib/testnames";
import { SITE_NAME, SITE_URL } from "@/lib/site";

export async function SectionExam({ code, g, section }: { code: string; g?: string; section: "syllabus" | "tests" }) {
  if (g) permanentRedirect(await legacyTarget(code, { g, section })); // old links with ?g=<group>
  const flow = await loadFlow(code);
  const { exam } = flow;
  const syllabus = section === "syllabus";
  if (syllabus && onlyPaper(flow)) redirect(`${paperPath(exam.code, flow.papers[0].key)}/syllabus`);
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
      <ExamHead exam={exam} backLabel={syllabus ? "Syllabus" : "Mock tests"} back={syllabus ? "/syllabus" : "/mock-tests"} crumbs={[{ label: exam.short_name }]} />
      <ExamAbout code={exam.code} />
      {jsonLd && <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd).replace(/</g, "\\u003c") }} />}
      {flow.papers.length === 0 ? (
        <p className="muted">The pattern and syllabus of {exam.short_name} are being added.</p>
      ) : (
        <>
          {onlyPaper(flow) ? <PaperKeep flow={flow} paper={flow.papers[0]} /> : <ContinueChip code={exam.code} />}
          {packs[0] && <PackBox slug={packs[0].slug} counts={testCounts(flow.tests)} />}
          <div className="tiles-head"><h2>{syllabus ? "Syllabus: choose your paper" : "What do you want to practise?"}</h2></div>
          <p className="muted">
            {syllabus ? "Each paper's syllabus, topic by topic, with the exam pattern on top." : onlyPaper(flow) ? "" : "Next, choose your paper."}{" "}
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
        </section>
      )}
    </>
  );
}

/** /mock-tests/CODE/full, /chapter and /pyq: a square for each paper, the same way for every exam. A paper's full mocks
 *  and previous-year papers open at …/full/PAPER, its chapter tests at the paper's own chapter page. Where there is
 *  only one paper, its tests show at once. Drop-downs on top jump to a paper or a test. */
export async function KindPage({ code, g, kind, group }: { code: string; g?: string; kind: Kind; group?: string }) {
  const flow = await loadFlow(code);
  if (g) permanentRedirect(await legacyTarget(code, { g, section: kind })); // old links
  const { exam } = flow;
  const { title } = KINDS[kind];
  const groups = kindGroups(flow, kind);
  if (kind === "chapter" && onlyPaper(flow) && groups[0]?.href) redirect(groups[0].href);
  const one = group ? groups.find((x) => x.key === group) : groups.length === 1 && kind !== "chapter" ? groups[0] : undefined;
  if (group && !one) notFound();
  const at = (x: PaperGroup) => ({ href: x.href ?? kindPath(exam.code, kind, x.key), label: shortPaper(x.name) });
  if (one) {
    const i = groups.indexOf(one);
    const names = [exam.name, exam.short_name];
    const list = kind === "full" ? [...one.tests].sort(natural)
      : [...one.tests].sort((a, b) => (b.pyq_year ?? 0) - (a.pyq_year ?? 0) || natural(a, b));
    return (
      <>
        <FlowHead flow={flow} extra={group ? [{ label: title, href: kindPath(exam.code, kind) }, { label: shortPaper(one.name) }] : [{ label: title }]} />
        <div className="tiles-head"><h2>{group ? one.name : title}</h2><span className="muted small">{plural(list.length, "test")}</span></div>
        {one.note && <p className="muted small">{one.note}</p>}
        <GoTo picks={[
          { label: kind === "pyq" ? "Subject" : "Paper", current: group && at(one).href, options: group ? groups.map(at) : [] },
          { label: "Test", options: list.length > 6 ? list.map((t) => ({ href: `/student/tests/${t.slug}`,
            label: kind === "pyq" ? `${t.pyq_year ?? ""} ${paperLabel(t)}` : shortTitle(t.title, names) })) : [] },
        ]} />
        <Progress slugs={list.map((t) => t.slug)} />
        {kind === "full" ? <MockList tests={list} names={names} /> : <PaperList tests={list} />}
        {group && <PrevNext prev={groups[i - 1] && at(groups[i - 1])} next={groups[i + 1] && at(groups[i + 1])} />}
      </>
    );
  }
  return (
    <>
      <FlowHead flow={flow} extra={[{ label: title }]} />
      <div className="tiles-head"><h2>{groups.length ? `${title}: choose your ${kind === "pyq" ? "subject" : "paper"}` : title}</h2></div>
      {groups.length === 0 && <p className="muted">None yet for this exam.</p>}
      {groups.length > 6 && <GoTo picks={[{ label: kind === "pyq" ? "Subject" : "Paper", options: groups.map(at) }]} />}
      <Tiles items={groups.map((x) => {
        const { href, label } = at(x);
        return { href, title: label, mark: paperMark(label), note: x.note, meta: plural(x.tests.length, "test"),
                 badge: x.tests.some((t) => t.is_free) ? "Free" : undefined };
      })} />
      <FlowLinks links={[{ href: sectionExamPath(exam.code, "tests"), label: "Back" }]} />
    </>
  );
}

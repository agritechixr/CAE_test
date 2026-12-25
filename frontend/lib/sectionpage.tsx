/** The pages behind the two menu entries, Syllabus (/syllabus/CODE) and Mock tests (/mock-tests/CODE): choose a paper
 *  and land straight on its syllabus or its tests. An exam with one paper skips the choice. */
import Link from "next/link";
import { permanentRedirect, redirect } from "next/navigation";
import ExamHead from "@/components/ExamHead";
import { SectionPapers } from "@/components/PaperPages";
import { legacyTarget, loadFlow, onlyPaper, paperPath } from "@/lib/paperflow";

export async function SectionExam({ code, g, section }: { code: string; g?: string; section: "syllabus" | "tests" }) {
  if (g) permanentRedirect(await legacyTarget(code, { g, section })); // old links with ?g=<group>
  const flow = await loadFlow(code);
  const { exam } = flow;
  if (onlyPaper(flow)) redirect(`${paperPath(exam.code, flow.papers[0].key)}/${section}`);
  const syllabus = section === "syllabus";
  const other = syllabus ? `/mock-tests/${exam.code}` : `/syllabus/${exam.code}`;
  return (
    <>
      <ExamHead exam={exam} section="exams" backLabel={syllabus ? "Syllabus" : "Mock tests"} back={syllabus ? "/syllabus" : "/mock-tests"}
                crumbs={[{ label: `${exam.short_name}: ${syllabus ? "syllabus" : "mock tests"}` }]} />
      {flow.papers.length === 0 ? (
        <p className="muted">The pattern and syllabus of {exam.short_name} are being added.</p>
      ) : (
        <>
          <div className="tiles-head"><h2>Choose your paper</h2></div>
          <p className="muted">
            {syllabus ? "Each paper's syllabus, topic by topic, with the exam pattern on top." : "Previous-year papers, full mocks and chapter-wise tests for each paper."}{" "}
            <Link href={other}>{syllabus ? "Go to mock tests →" : "See the syllabus →"}</Link>
          </p>
          <SectionPapers flow={flow} section={section} />
        </>
      )}
    </>
  );
}

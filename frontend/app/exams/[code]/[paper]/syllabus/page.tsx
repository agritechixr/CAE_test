import type { Metadata } from "next";
import Link from "next/link";
import { FlowHead, FlowLinks, PaperKeep, PatternPills } from "@/components/PaperPages";
import type { Topic } from "@/lib/api";
import { areasOf, loadPaper, onlyPaper, paperPath, practiceKey, plural, sectionExamPath } from "@/lib/paperflow";
import { examYear } from "@/lib/site";

export const dynamic = "force-dynamic";

export async function generateMetadata({ params }: { params: Promise<{ code: string; paper: string }> }): Promise<Metadata> {
  const { code, paper } = await params;
  const { flow, paper: p } = await loadPaper(code, paper);
  const name = onlyPaper(flow) ? "" : ` ${p.head ? `${p.head.name} ${p.name}` : p.name}`;
  return { title: `${flow.exam.short_name}${name} syllabus ${examYear()}: topic by topic, with the exam pattern`,
           description: `${flow.exam.name}${name} syllabus: ${p.subjects.flatMap((s) => s.topics).slice(0, 8).join(", ")} and more, with the exam pattern and marking.` };
}

function Subtopics({ topics }: { topics: Topic[] }) {
  if (topics.length === 0) return null;
  return <ul className="topics">{topics.map((t) => <li key={t.id}>{t.name}<Subtopics topics={t.subtopics} /></li>)}</ul>;
}

/** A paper's syllabus: the pattern on top, then each subject's broad topics with their detailed topics, each linked
 *  to its chapter-wise tests. */
export default async function PaperSyllabus({ params }: { params: Promise<{ code: string; paper: string }> }) {
  const { code, paper: key } = await params;
  const { flow, paper, tests } = await loadPaper(code, key);
  const areas = areasOf(paper, tests);
  const base = paperPath(flow.exam.code, paper.key);
  const practise = (name: string) => {
    const k = practiceKey(areas, name);
    return k && <Link className="small practise" href={`${base}/tests/chapter/${k}`}>Practise this topic →</Link>;
  };
  const p = paper.pattern;
  return (
    <>
      <FlowHead flow={flow} paper={paper} extra={[{ label: "Syllabus" }]} section="syllabus" />
      <PaperKeep flow={flow} paper={paper} />
      {p && (
        <section className="card pattern-card">
          <h2>Exam pattern</h2>
          <PatternPills p={p} />
          {p.sections && p.sections.length > 1 && (
            <table className="small"><tbody>
              {p.sections.map((s) => (
                <tr key={s.name}><th>{s.name}</th><td>{s.questions} questions, {s.marks} marks{s.duration_minutes ? `, ${s.duration_minutes} min` : ""}</td></tr>
              ))}
            </tbody></table>
          )}
        </section>
      )}
      <div className="tiles-head"><h2>Syllabus</h2></div>
      {paper.subjects.length === 0 && <p className="muted">The syllabus of this paper is being added.</p>}
      {paper.subjects.map((s) => (
        <section key={s.name} className="syl-subject">
          {paper.subjects.length > 1 && (
            <div className="syl-subject-head">
              <h3>{s.name}</h3>
              <span className="muted small">{plural(s.topics.length, "topic")}{s.weightage != null && <> · about {s.weightage}% of the marks</>}</span>
              {practise(s.name)}
            </div>
          )}
          {s.description && <p className="subject-note">{s.description}</p>}
          {(s.tree ?? []).length > 0 ? (
            <div className="accordion">
              {s.tree!.map((t) => (
                <details key={t.id} open={paper.subjects.length === 1 && t.subtopics.length > 0}>
                  <summary>
                    <span>{t.name}</span>
                    <span className="muted small">{t.subtopics.length > 0 && plural(t.subtopics.length, "topic")}</span>
                  </summary>
                  <div className="syl-topic-body">
                    {t.subtopics.length > 0 ? <Subtopics topics={t.subtopics} /> : <p className="muted small">No further split in the official syllabus.</p>}
                    {paper.subjects.length === 1 && practise(t.name)}
                  </div>
                </details>
              ))}
            </div>
          ) : <p className="muted small">See the official syllabus for this subject.</p>}
        </section>
      ))}
      {(flow.exam.docs ?? []).length > 0 && (
        <section className="documents">
          <h3>Official syllabus</h3>
          <ul>{flow.exam.docs!.map((d) => <li key={d.url}><a href={d.url} target="_blank" rel="noopener noreferrer">{d.title} (PDF)</a></li>)}</ul>
        </section>
      )}
      <FlowLinks links={[{ href: `${base}/tests`, label: "Go to tests", primary: true },
                         { href: onlyPaper(flow) ? "/syllabus" : sectionExamPath(flow.exam.code, "syllabus"), label: "Back" }]} />
    </>
  );
}

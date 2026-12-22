import { initials, slugify, type TileItem, Tiles } from "@/components/ExamNav";
import type { ExamInfo } from "@/lib/examinfo";

export const subjectPath = (code: string, name: string) => `/syllabus/${code}/${slugify(name)}`;

/** An exam's subjects as tiles; each opens its own page with the topics. */
export default function SyllabusTiles({ exam }: { exam: ExamInfo }) {
  const tile = (s: ExamInfo["subjects"][number]): TileItem => {
    // "Group (Branch) - <exam> Mains" reads as "Group (Branch)", marked by the branch's initials.
    const title = s.name.replace(` - ${exam.short_name} Mains`, "");
    return {
    href: subjectPath(exam.code, s.name), title, mark: initials((title !== s.name && title.match(/\(([^)]+)\)$/)?.[1]) || title),
    meta: `${s.topics.length} topic${s.topics.length === 1 ? "" : "s"}`,
    note: s.weightage != null ? `about ${s.weightage}% of the marks` : undefined,
    badge: s.general ? "General" : undefined,
    };
  };
  const core = exam.subjects.filter((s) => !s.general);
  const general = exam.subjects.filter((s) => s.general);
  return (
    <>
      {core.length > 0 && general.length > 0 && <div className="tiles-head"><h3>Technical subjects</h3></div>}
      <Tiles items={core.map(tile)} />
      {general.length > 0 && (
        <>
          {core.length > 0 && <div className="tiles-head"><h3>General subjects</h3></div>}
          <Tiles items={general.map(tile)} />
        </>
      )}
    </>
  );
}

import type { ExamInfo } from "@/lib/examinfo";

const norm = (s: string) => s.toLowerCase().normalize("NFKD");

export type ShownSubject = ExamInfo["subjects"][number] & { shown: string[] };

/** The subjects of an exam that match a search (all of them when `q` is empty), with the matching topics. */
export function matchSubjects(exam: ExamInfo, q: string): ShownSubject[] {
  return exam.subjects.map((s) => {
    const nameHit = Boolean(q) && norm(s.name).includes(q);
    const shown = !q || nameHit ? s.topics : s.topics.filter((t) => norm(t).includes(q));
    return { ...s, shown, hit: !q || nameHit || shown.length > 0 };
  }).filter((s) => s.hit);
}

export { norm };

type Pattern = ExamInfo["patterns"][number];

/** Papers with the same format and a shared name before " - " (one Mains per functional group) shown as one row. */
function glance(patterns: Pattern[]): { p: Pattern; name: string; groups: string[] }[] {
  const rows: { p: Pattern; name: string; groups: string[]; key: string }[] = [];
  for (const p of patterns) {
    const [head, ...rest] = p.name.split(" - ");
    const key = [head, p.questions, p.marks, p.duration, p.marking].join("|");
    const same = rest.length > 0 ? rows.find((r) => r.key === key) : undefined;
    if (same) same.groups.push(rest.join(" - "));
    else rows.push({ p, name: p.name, groups: rest.length > 0 ? [rest.join(" - ")] : [], key });
  }
  return rows.map((r) => r.groups.length > 1 ? { ...r, name: r.p.name.split(" - ")[0] }
                                            : { ...r, groups: [] });
}

/** An exam's pattern (when not searching) and its subjects with their topics; `q` marks and opens the matches. */
export default function SyllabusBody({ exam, subjects, q = "" }: { exam: ExamInfo; subjects: ShownSubject[]; q?: string }) {
  return (
    <>
      {!q && glance(exam.patterns).map(({ p, name, groups }) => (
        <div key={p.name} className="glance">
          {exam.patterns.length > 1 && <div className="glance-name">{name}</div>}
          {groups.length > 0 && <div className="muted small">One paper per functional group, all in this format: {groups.map((g) => g.match(/\(([^)]+)\)$/)?.[1] ?? g).join(", ")}.</div>}
          <div className="pills">
            {p.questions != null && <span className="pill">{p.questions} questions</span>}
            {p.marks != null && <span className="pill">{p.marks} marks</span>}
            <span className="pill">{p.duration} min</span>
            <span className={`pill${/no negative/i.test(p.marking) ? " ok" : " warn"}`}>{p.marking}</span>
          </div>
        </div>
      ))}
      {subjects.length > 0 && <div className="accordion">
        {subjects.map((s) => (
          <details key={`${s.name}-${Boolean(q)}`} open={Boolean(q)}>
            <summary>
              <span>{s.name}{s.general && <span className="badge">General</span>}</span>
              <span className="muted small">{s.weightage != null && <>~{s.weightage}% · </>}{s.topics.length} topics</span>
            </summary>
            {s.shown.length > 0 ? (
              <div className="topic-chips">
                {s.shown.map((t) => <span key={t} className={`topic-chip${q && norm(t).includes(q) ? " hit" : ""}`}>{t}</span>)}
              </div>
            ) : <p className="muted small topic-none">See the full syllabus for details.</p>}
          </details>
        ))}
      </div>}
    </>
  );
}

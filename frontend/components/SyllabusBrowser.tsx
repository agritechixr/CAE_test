"use client";

import Link from "next/link";
import { useDeferredValue, useState } from "react";
import ExamDropList, { type DropItem } from "@/components/ExamDropList";
import type { ExamInfo } from "@/lib/examinfo";

const norm = (s: string) => s.toLowerCase().normalize("NFKD");

/** Every exam's syllabus, one row per exam, with a search across all topics. */
export default function SyllabusBrowser({ exams, open }: { exams: ExamInfo[]; open: string | null }) {
  const [query, setQuery] = useState("");
  const q = norm(useDeferredValue(query).trim());

  let matches = 0;
  const items: DropItem[] = exams.flatMap((e) => {
    const subjects = e.subjects.map((s) => {
      const nameHit = Boolean(q) && norm(s.name).includes(q);
      const shown = !q || nameHit ? s.topics : s.topics.filter((t) => norm(t).includes(q));
      return { ...s, shown, hit: !q || nameHit || shown.length > 0 };
    }).filter((s) => s.hit);
    if (q && subjects.length === 0) return [];
    const found = subjects.reduce((n, s) => n + s.shown.length, 0);
    matches += found;
    const topics = e.subjects.reduce((n, s) => n + s.topics.length, 0);
    return [{
      code: e.code,
      category: e.category,
      empty: e.subjects.length === 0,
      summary: (
        <>
          <span className="exam-drop-name"><b>{e.short_name}</b><span className="muted small">{e.name}</span></span>
          <span className="exam-drop-count">
            {q ? `${found} matching topic${found === 1 ? "" : "s"}` : `${e.subjects.length} subjects${topics ? ` · ${topics} topics` : ""}`}
          </span>
        </>
      ),
      body: (
        <>
          {!q && e.patterns.map((p) => (
            <div key={p.name} className="glance">
              {e.patterns.length > 1 && <div className="glance-name">{p.name}</div>}
              <div className="pills">
                {p.questions != null && <span className="pill">{p.questions} questions</span>}
                {p.marks != null && <span className="pill">{p.marks} marks</span>}
                <span className="pill">{p.duration} min</span>
                <span className={`pill${/no negative/i.test(p.marking) ? " ok" : " warn"}`}>{p.marking}</span>
              </div>
            </div>
          ))}
          <div className="accordion">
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
          </div>
          <div className="exam-drop-links">
            <Link href={`/exams/${e.code}`}>Full syllabus, pattern and official PDF →</Link>
            <Link href={`/papers?exam=${e.code}`}>Previous-year papers →</Link>
            <Link href={`/mock-tests?exam=${e.code}`}>Mock tests →</Link>
          </div>
        </>
      ),
    }];
  });

  return (
    <>
      <div className="list-search">
        <input type="search" value={query} onChange={(e) => setQuery(e.target.value)} aria-label="Search the syllabus of every exam"
               placeholder="Search a topic in every exam, e.g. hydrology, tractor, drying…" />
        {q && <span className="muted small">{matches} matching topic{matches === 1 ? "" : "s"} in {items.length} exam{items.length === 1 ? "" : "s"}</span>}
      </div>
      {q && items.length === 0 ? (
        <p className="muted">No topic matches “{query}”. Try a shorter word.</p>
      ) : (
        <ExamDropList items={items} open={open} openAll={Boolean(q)} />
      )}
    </>
  );
}

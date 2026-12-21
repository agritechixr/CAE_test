"use client";

import { useDeferredValue, useState } from "react";
import ExamCards, { type ExamCardItem } from "@/components/ExamCards";
import SyllabusBody, { matchSubjects, norm } from "@/components/SyllabusBody";
import type { ExamInfo } from "@/lib/examinfo";

/** Every exam's syllabus as cards (each opens /syllabus/CODE), with a search across all topics: while searching,
 * the matching subjects and topics of every exam are shown one under the other. */
export default function SyllabusBrowser({ exams }: { exams: ExamInfo[] }) {
  const [query, setQuery] = useState("");
  const q = norm(useDeferredValue(query).trim());

  let matches = 0;
  const items: ExamCardItem[] = exams.flatMap((e) => {
    const subjects = matchSubjects(e, q);
    if (q && subjects.length === 0) return [];
    matches += subjects.reduce((n, s) => n + s.shown.length, 0);
    const topics = e.subjects.reduce((n, s) => n + s.topics.length, 0);
    return [{
      code: e.code,
      category: e.category,
      short: e.short_name,
      name: e.name,
      empty: e.subjects.length === 0,
      chips: [[e.subjects.length, e.subjects.length === 1 ? "Subject" : "Subjects"], [topics, "Topics"],
        [e.patterns.length > 1 ? e.patterns.length : 0, "Exam papers"]],
      body: q ? <SyllabusBody exam={e} subjects={subjects} q={q} /> : undefined,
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
        <ExamCards items={items} base="/syllabus" openAll={Boolean(q)} action="View syllabus" showPrice={false} />
      )}
    </>
  );
}

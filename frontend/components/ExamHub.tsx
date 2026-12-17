"use client";

import Link from "next/link";
import { useEffect, useMemo, useRef, useState } from "react";
import type { PublicTest } from "@/lib/api";
import { rupees } from "@/lib/series";

/** What the home page needs to know about one exam (trimmed on the server). */
export type ExamInfo = {
  code: string;
  short_name: string;
  name: string;
  conducting_body: string | null;
  category: string;
  patterns: { name: string; duration: number; questions: number | null; marks: number | null; marking: string }[];
  subjects: { name: string; general: boolean; weightage: number | null; topics: string[] }[];
};

const STORE = "home-exam";
const num = (v: string) => Number(v).toString();
const norm = (s: string) => s.toLowerCase().normalize("NFKD");

function paperLabel(t: PublicTest) {
  const part = t.title.match(/Paper\s+([IVX]+|\d+)\b/);
  if (part) return `Paper ${part[1]}`;
  const shift = t.title.match(/\(shift\s+(\d+)\)/i);
  return shift ? `Shift ${shift[1]}` : "Full paper";
}

/** Short name of a past paper for a button: year, and the paper when the exam sets several. */
function paperButton(t: PublicTest) {
  const label = paperLabel(t);
  return [t.pyq_year, t.paper, label !== "Full paper" ? label : t.paper ? "" : "paper"].filter(Boolean).join(" ");
}

function PaperRow({ t }: { t: PublicTest }) {
  return (
    <li>
      <div className="paper-row">
        <span className="paper-year">{t.pyq_year}</span>
        <span className="paper-info">
          <b>{paperLabel(t)}</b>
          <span className="muted small">{t.question_count} Q · {num(t.total_marks)} marks · {t.duration_minutes} min</span>
        </span>
        <TestActions t={t} />
      </div>
    </li>
  );
}

/** "Free demo" and "full test" buttons for a test: the full test is free, or unlocked by its pack. */
function TestActions({ t }: { t: PublicTest }) {
  const pack = t.unlock_with[0];
  return (
    <div className="test-actions">
      {t.demo && (
        <Link className="button small" href={`/student/tests/${t.demo.slug}`} title={`${t.demo.question_count} questions, ${t.demo.duration_minutes} min`}>
          🎁 Free demo · {t.demo.question_count} Q
        </Link>
      )}
      {t.is_free ? (
        <Link className="button small secondary" href={`/student/tests/${t.slug}`}>Start test</Link>
      ) : pack ? (
        <Link className="button small secondary" href={`/series/${pack.slug}`}>🔒 Full test · {rupees(pack.price_paise)}</Link>
      ) : null}
    </div>
  );
}

function TestTile({ t, label }: { t: PublicTest; label?: string }) {
  return (
    <div className="card test-tile lift">
      <div className="row-between">
        <h3><Link href={`/student/tests/${t.slug}`}>{label ?? t.title}</Link></h3>
        {t.is_free ? <span className="badge free">Free</span> : t.demo && <span className="badge free">Free demo</span>}
      </div>
      <div className="tile-facts">
        <span>❓ {t.question_count} Q</span>
        <span>🏆 {num(t.total_marks)} marks</span>
        <span>⏱ {t.duration_minutes} min</span>
      </div>
      <TestActions t={t} />
    </div>
  );
}

/**
 * The home page's main part: the student picks their exam once (remembered on this device)
 * and sees its syllabus and previous-year papers, then its mock tests, full-length or topic-wise.
 */
export default function ExamHub({ exams, tests }: { exams: ExamInfo[]; tests: PublicTest[] }) {
  const [code, setCode] = useState(exams[0]?.code ?? "");
  const [mode, setMode] = useState<"full" | "topic">("topic");
  const [syllabusQuery, setSyllabusQuery] = useState("");
  const [topicQuery, setTopicQuery] = useState("");
  const [subject, setSubject] = useState("");
  const [allPapers, setAllPapers] = useState(false);
  const hubRef = useRef<HTMLDivElement>(null);

  // A link to one exam (/?exam=ICAR_PG), else the remembered choice from an earlier visit.
  useEffect(() => {
    const linked = new URLSearchParams(window.location.search).get("exam")?.toUpperCase();
    const saved = window.localStorage.getItem(STORE);
    const pick = [linked, saved].find((c) => c && exams.some((e) => e.code === c));
    if (pick) setCode(pick);
  }, [exams]);

  const exam = exams.find((e) => e.code === code) ?? exams[0];
  const papers = tests.filter((t) => t.exam_code === code && t.kind === "previous_year");
  const full = tests.filter((t) => t.exam_code === code && t.kind === "full_length");
  const topic = tests.filter((t) => t.exam_code === code && (t.kind === "topic_wise" || t.kind === "subject_wise"));
  // Exams that set several papers a year (ICAR PG: one per subject) list them by paper; the exam's
  // own paper (no name, or the one with the most papers on a tie) first, then the rest A to Z.
  const byPaper = new Map<string, PublicTest[]>();
  for (const t of papers) {
    const key = t.paper ?? "";
    byPaper.set(key, [...(byPaper.get(key) ?? []), t]);
  }
  const paperGroups = [...byPaper.entries()].sort(([a], [b]) =>
    (a === "" ? -1 : b === "" ? 1 : 0) || mainFirst(a, b) || a.localeCompare(b));
  function mainFirst(a: string, b: string) {
    const main = exam?.name.toLowerCase() ?? "";
    return Number(main.includes(b.toLowerCase())) - Number(main.includes(a.toLowerCase()));
  }

  // A new exam: start on whichever kind of mock test it has, with filters cleared.
  useEffect(() => {
    setMode(full.length ? "full" : "topic");
    setSyllabusQuery("");
    setTopicQuery("");
    setSubject("");
    setAllPapers(false);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [code]);

  const choose = (c: string, scroll = false) => {
    setCode(c);
    window.localStorage.setItem(STORE, c);
    if (scroll) hubRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
  };

  const q = norm(syllabusQuery.trim());
  const subjects = useMemo(() => (exam?.subjects ?? []).map((s) => ({
    ...s,
    shown: q ? s.topics.filter((t) => norm(t).includes(q)) : s.topics,
    nameHit: q ? norm(s.name).includes(q) : false,
  })).filter((s) => !q || s.nameHit || s.shown.length > 0), [exam, q]);
  const topicMatches = subjects.reduce((n, s) => n + (s.nameHit ? s.topics.length : s.shown.length), 0);

  const tq = norm(topicQuery.trim());
  const topicSubjects = [...new Set(topic.map((t) => t.subject ?? "Other topics"))];
  const shownTopic = topic.filter((t) => (!subject || (t.subject ?? "Other topics") === subject)
    && (!tq || norm(`${t.title} ${t.topic ?? ""} ${t.subject ?? ""}`).includes(tq)));
  const bySubject = new Map<string, PublicTest[]>();
  for (const t of shownTopic) {
    const key = t.subject ?? "Other topics";
    bySubject.set(key, [...(bySubject.get(key) ?? []), t]);
  }

  if (!exam) return null;
  const counts = (c: string) => tests.filter((t) => t.exam_code === c).length;

  return (
    <>
      {/* Exam chooser: stays at the top of the screen while scrolling the two sections. */}
      <div className="exam-picker" ref={hubRef} id="choose-exam">
        <span className="step-label">I am preparing for</span>
        <div className="exam-chips" role="tablist" aria-label="Examination">
          {exams.map((e) => (
            <button key={e.code} role="tab" aria-selected={e.code === code} title={e.name}
                    className={`chip big${e.code === code ? " active" : ""}`} onClick={() => choose(e.code)}>
              {e.short_name}
              {counts(e.code) > 0 && <span className="chip-count">{counts(e.code)}</span>}
            </button>
          ))}
        </div>
      </div>

      <div key={code} className="fade-in">
        {/* Section 1: syllabus and previous-year papers */}
        <section id="syllabus" className="home-section">
          <div className="section-head">
            <span className="section-no">1</span>
            <div>
              <h2>Syllabus &amp; previous-year papers <span className="muted">· {exam.short_name}</span></h2>
              <p className="muted">{exam.name}{exam.conducting_body && <> · {exam.conducting_body}</>}</p>
            </div>
          </div>

          <div className="hub-grid">
            <div className="card">
              <h3>Exam at a glance</h3>
              {exam.patterns.length === 0 && <p className="muted small">Pattern not yet published.</p>}
              {exam.patterns.map((p) => (
                <div key={p.name} className="glance">
                  {exam.patterns.length > 1 && <div className="glance-name">{p.name}</div>}
                  <div className="pills">
                    {p.questions != null && <span className="pill">❓ {p.questions} questions</span>}
                    {p.marks != null && <span className="pill">🏆 {p.marks} marks</span>}
                    <span className="pill">⏱ {p.duration} min</span>
                    <span className={`pill${/no negative/i.test(p.marking) ? " ok" : " warn"}`}>{p.marking}</span>
                  </div>
                </div>
              ))}

              <div className="row-between syllabus-head">
                <h3>Syllabus</h3>
                <Link className="small" href={`/exams/${exam.code}`}>Full syllabus &amp; official PDF →</Link>
              </div>
              <input className="search-box" type="search" placeholder="Search a topic, e.g. hydrology, tractor, drying…"
                     value={syllabusQuery} onChange={(e) => setSyllabusQuery(e.target.value)} aria-label="Search the syllabus" />
              {q && <p className="muted small">{topicMatches} matching topic{topicMatches === 1 ? "" : "s"}</p>}
              <div className="accordion">
                {subjects.map((s, i) => (
                  <details key={s.name} open={Boolean(q) || (i === 0 && subjects.length <= 3)}>
                    <summary>
                      <span>{s.name}{s.general && <span className="badge">General</span>}</span>
                      <span className="muted small">
                        {s.weightage != null && <>~{s.weightage}% · </>}{s.topics.length} topics
                      </span>
                    </summary>
                    {(s.nameHit ? s.topics : s.shown).length > 0 ? (
                      <div className="topic-chips">
                        {(s.nameHit ? s.topics : s.shown).map((t) => <span key={t} className="topic-chip">{t}</span>)}
                      </div>
                    ) : <p className="muted small">See the full syllabus for details.</p>}
                  </details>
                ))}
                {q && subjects.length === 0 && <p className="muted small">No topic matches “{syllabusQuery}”.</p>}
              </div>
            </div>

            <div className="card">
              <h3>Previous-year papers</h3>
              {papers.length > 0 && paperGroups.length > 1 ? (
                <>
                  <p className="muted small">
                    {papers.length} real papers in {paperGroups.length} subjects, as timed tests with answers and worked
                    solutions. Open a subject to see its papers; one paper is free after you log in.
                  </p>
                  <div className="accordion paper-groups">
                    {paperGroups.map(([name, list], i) => {
                      const years = list.map((t) => t.pyq_year ?? 0).filter(Boolean);
                      return (
                        <details key={name || "main"} open={i === 0}>
                          <summary>
                            <span>{name || exam.short_name}{list.some((t) => t.is_free) && <span className="badge free">Free paper</span>}</span>
                            <span className="muted small">
                              {list.length} paper{list.length === 1 ? "" : "s"}
                              {years.length > 0 && <> · {Math.min(...years)}–{Math.max(...years)}</>}
                            </span>
                          </summary>
                          <ul className="paper-list">{list.map((t) => <PaperRow key={t.slug} t={t} />)}</ul>
                        </details>
                      );
                    })}
                  </div>
                </>
              ) : papers.length > 0 ? (
                <>
                  <p className="muted small">Real papers as timed tests, with answers and worked solutions. One of them is free after you log in.</p>
                  <ul className="paper-list">
                    {(allPapers ? papers : papers.slice(0, 5)).map((t) => <PaperRow key={t.slug} t={t} />)}
                  </ul>
                  {papers.length > 5 && (
                    <button className="link show-more" onClick={() => setAllPapers(!allPapers)}>
                      {allPapers ? "Show fewer" : `Show all ${papers.length} papers`}
                    </button>
                  )}
                </>
              ) : (
                <div className="empty-state">
                  <span aria-hidden>🗂</span>
                  <p><b>Coming soon</b></p>
                  <p className="muted small">Past papers for {exam.short_name} are being added.
                    {topic.length + full.length > 0 && <> Meanwhile, try the mock tests below.</>}</p>
                </div>
              )}
            </div>
          </div>
        </section>

        {/* Section 2: mock tests, full-length or topic-wise */}
        <section id="mock-tests" className="home-section">
          <div className="section-head">
            <span className="section-no">2</span>
            <div>
              <h2>Mock tests <span className="muted">· {exam.short_name}</span></h2>
              <p className="muted">Choose a full-length test or practise one topic at a time.</p>
            </div>
          </div>

          <div className="picker">
            <div className="segmented" role="tablist" aria-label="Type of test">
              <button role="tab" aria-selected={mode === "full"} className={mode === "full" ? "active" : ""}
                      onClick={() => setMode("full")}>
                <b>📄 Full-length test <span className="seg-count">{full.length}</span></b>
                <span>Whole syllabus in the real pattern and timing</span>
              </button>
              <button role="tab" aria-selected={mode === "topic"} className={mode === "topic" ? "active" : ""}
                      onClick={() => setMode("topic")}>
                <b>🎯 Topic-wise test <span className="seg-count">{topic.length}</span></b>
                <span>Short tests on one subject or topic</span>
              </button>
            </div>

            <div key={mode} className="fade-in">
              {mode === "full" ? (
                full.length > 0 ? (
                  <div className="grid">{full.map((t) => <TestTile key={t.slug} t={t} />)}</div>
                ) : (
                  <div className="empty-state">
                    <span aria-hidden>📄</span>
                    <p><b>Full-length mocks for {exam.short_name} are being prepared.</b></p>
                    {papers.length > 0 ? (
                      <>
                        <p className="muted small">A previous-year paper is a full test in the real pattern. Try one:</p>
                        <div className="actions center">
                          {(paperGroups[0]?.[1] ?? papers).slice(0, 3).map((p) => (
                            <Link key={p.slug} className="button small secondary" href={`/student/tests/${p.slug}`}>
                              {paperButton(p)}
                            </Link>
                          ))}
                        </div>
                      </>
                    ) : topic.length > 0 ? (
                      <button className="button small secondary" onClick={() => setMode("topic")}>See topic-wise tests</button>
                    ) : null}
                  </div>
                )
              ) : topic.length > 0 ? (
                <>
                  <div className="topic-filters">
                    <input className="search-box" type="search" placeholder="Search topic tests…" value={topicQuery}
                           onChange={(e) => setTopicQuery(e.target.value)} aria-label="Search topic tests" />
                    {topicSubjects.length > 1 && (
                      <div className="exam-chips">
                        <button className={`chip${subject === "" ? " active" : ""}`} onClick={() => setSubject("")}>All subjects</button>
                        {topicSubjects.map((s) => (
                          <button key={s} className={`chip${subject === s ? " active" : ""}`} onClick={() => setSubject(s)}>{s}</button>
                        ))}
                      </div>
                    )}
                  </div>
                  {[...bySubject.entries()].map(([s, list]) => (
                    <div key={s} className="subject-group">
                      <h3 className="subject-title">{s}</h3>
                      <div className="grid">{list.map((t) => <TestTile key={t.slug} t={t} label={t.topic ?? t.title} />)}</div>
                    </div>
                  ))}
                  {shownTopic.length === 0 && <p className="muted">No topic test matches. Clear the search to see all.</p>}
                </>
              ) : (
                <div className="empty-state">
                  <span aria-hidden>🎯</span>
                  <p><b>Topic-wise tests for {exam.short_name} are being prepared.</b></p>
                  <p className="muted small">The syllabus above shows the topics they will cover.</p>
                </div>
              )}
            </div>
          </div>
        </section>
      </div>

      {/* All exams side by side; a row switches the page to that exam. */}
      <section className="home-section">
        <h2>Compare exams</h2>
        <div className="table-wrap card flush">
          <table className="compare">
            <thead>
              <tr><th>Exam</th><th>Questions</th><th>Time</th><th>Marking</th><th>Past papers</th><th>Mock tests</th></tr>
            </thead>
            <tbody>
              {exams.map((e) => {
                const p = e.patterns[0];
                return (
                  <tr key={e.code} className={e.code === code ? "current" : ""} onClick={() => choose(e.code, true)}
                      tabIndex={0} onKeyDown={(ev) => ev.key === "Enter" && choose(e.code, true)}>
                    <td><b>{e.short_name}</b><div className="muted small">{e.category}</div></td>
                    <td>{p?.questions ?? "–"}{e.patterns.length > 1 && <span className="muted small"> ×{e.patterns.length} papers</span>}</td>
                    <td>{p ? `${p.duration} min` : "–"}</td>
                    <td className="small">{p?.marking ?? "–"}</td>
                    <td>{tests.filter((t) => t.exam_code === e.code && t.kind === "previous_year").length || "–"}</td>
                    <td>{tests.filter((t) => t.exam_code === e.code && t.kind !== "previous_year").length || "–"}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
        <p className="muted small">Click an exam to see its syllabus, papers and tests.</p>
      </section>
    </>
  );
}

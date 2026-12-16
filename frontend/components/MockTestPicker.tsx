"use client";

import Link from "next/link";
import { useState } from "react";
import type { PublicTest } from "@/lib/api";

type Exam = { code: string; short_name: string; name: string };
type Mode = "full" | "topic";

const num = (v: string) => Number(v).toString();

function TestTile({ t, label }: { t: PublicTest; label?: string }) {
  return (
    <div className="card test-tile">
      <div className="row-between">
        <h3>{label ?? t.title}</h3>
        {t.is_free && <span className="badge free">Free</span>}
      </div>
      <div className="muted small">
        {t.question_count} questions · {num(t.total_marks)} marks · {t.duration_minutes} min
      </div>
      <p className="tile-action">
        <Link className="button small" href={`/student/tests/${t.slug}`}>
          {t.is_free ? "Start test" : "View test"}
        </Link>
      </p>
    </div>
  );
}

/** Mock tests on the home page: pick an exam, then full-length or topic-wise tests. */
export default function MockTestPicker({ exams, tests }: { exams: Exam[]; tests: PublicTest[] }) {
  const mocks = tests.filter((t) => t.kind !== "previous_year");
  const withTests = exams.find((e) => mocks.some((t) => t.exam_code === e.code));
  const [exam, setExam] = useState(withTests?.code ?? exams[0]?.code ?? "");
  const forExam = mocks.filter((t) => t.exam_code === exam);
  const full = forExam.filter((t) => t.kind === "full_length");
  const topic = forExam.filter((t) => t.kind === "topic_wise" || t.kind === "subject_wise");
  const [mode, setMode] = useState<Mode>(full.length ? "full" : "topic");
  const papers = tests.filter((t) => t.exam_code === exam && t.kind === "previous_year");
  const current = exams.find((e) => e.code === exam);

  // Topic-wise tests grouped by subject.
  const bySubject = new Map<string, PublicTest[]>();
  for (const t of topic) {
    const key = t.subject ?? "Other topics";
    bySubject.set(key, [...(bySubject.get(key) ?? []), t]);
  }

  return (
    <div className="picker">
      <div className="picker-step">
        <span className="step-label">1. Choose your exam</span>
        <div className="exam-chips" role="tablist" aria-label="Examination">
          {exams.map((e) => {
            const n = mocks.filter((t) => t.exam_code === e.code).length;
            return (
              <button key={e.code} role="tab" aria-selected={e.code === exam}
                      className={`chip${e.code === exam ? " active" : ""}`} onClick={() => setExam(e.code)}>
                {e.short_name}{n > 0 && <span className="chip-count">{n}</span>}
              </button>
            );
          })}
        </div>
      </div>

      <div className="picker-step">
        <span className="step-label">2. Choose the type of test</span>
        <div className="segmented" role="tablist" aria-label="Type of test">
          <button role="tab" aria-selected={mode === "full"} className={mode === "full" ? "active" : ""}
                  onClick={() => setMode("full")}>
            <b>Full-length test</b>
            <span>Whole syllabus, exam pattern and timing · {full.length} available</span>
          </button>
          <button role="tab" aria-selected={mode === "topic"} className={mode === "topic" ? "active" : ""}
                  onClick={() => setMode("topic")}>
            <b>Topic-wise test</b>
            <span>Short tests on one subject or topic · {topic.length} available</span>
          </button>
        </div>
      </div>

      {mode === "full" ? (
        full.length > 0 ? (
          <div className="grid">{full.map((t) => <TestTile key={t.slug} t={t} />)}</div>
        ) : (
          <div className="card empty">
            <p><b>Full-length mock tests for {current?.short_name} are being prepared.</b></p>
            {papers.length > 0 ? (
              <p className="muted">
                Meanwhile, a previous-year paper works as a full test with the real pattern and timing:{" "}
                {papers.slice(0, 3).map((p, i) => (
                  <span key={p.slug}>{i > 0 && ", "}<Link href={`/student/tests/${p.slug}`}>{p.title.replace(/ previous-year paper$/, "")}</Link></span>
                ))}.
              </p>
            ) : (
              <p className="muted">See the <Link href={`/exams/${exam}`}>syllabus and pattern</Link> to start preparing.</p>
            )}
          </div>
        )
      ) : topic.length > 0 ? (
        [...bySubject.entries()].map(([subject, list]) => (
          <div key={subject} className="subject-group">
            <h3 className="subject-title">{subject}</h3>
            <div className="grid">{list.map((t) => <TestTile key={t.slug} t={t} label={t.topic ?? t.title} />)}</div>
          </div>
        ))
      ) : (
        <div className="card empty">
          <p><b>Topic-wise tests for {current?.short_name} are being prepared.</b></p>
          <p className="muted">See the <Link href={`/exams/${exam}`}>syllabus</Link> for the topics they will cover.</p>
        </div>
      )}
    </div>
  );
}

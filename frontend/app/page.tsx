import Link from "next/link";
import BackToTop from "@/components/BackToTop";
import ExamHub, { type ExamInfo } from "@/components/ExamHub";
import { api, type ExaminationDetail, type PublicTest } from "@/lib/api";

export const dynamic = "force-dynamic";

const FEATURES = [
  { icon: "📘", href: "#syllabus", title: "Syllabus and exam pattern",
    text: "Every exam's official syllabus, topic by topic, with questions, marks, time and negative marking." },
  { icon: "📝", href: "#syllabus", title: "Previous-year papers (PYQ)",
    text: "Real past papers as timed tests in the exam's own pattern, with answers and worked solutions." },
  { icon: "⏱", href: "#mock-tests", title: "Mock tests",
    text: "Full-length tests in the exam pattern, and short topic-wise tests to practise one subject at a time." },
  { icon: "📊", href: "/student/performance", title: "Result and analysis",
    text: "Score, section-wise marks, strong and weak topics, progress over attempts, and a review of every question." },
];

/** Only what the home page shows: pattern facts and subject/topic names. */
function trim(e: ExaminationDetail, category: string): ExamInfo {
  return {
    code: e.code, short_name: e.short_name, name: e.name, conducting_body: e.conducting_body, category,
    patterns: e.patterns.map((p) => ({
      name: p.name, duration: p.duration_minutes, questions: p.total_questions,
      marks: p.total_marks != null ? Number(p.total_marks) : null, marking: p.marking_scheme.name,
    })),
    subjects: e.subject_links.map((l) => ({
      name: l.subject.name, general: l.is_general,
      weightage: l.weightage_percent != null ? Number(l.weightage_percent) : null,
      topics: l.subject.topics.map((t) => t.name),
    })),
  };
}

export default async function Home() {
  let exams: ExamInfo[] = [];
  let tests: PublicTest[] = [];
  let failed = false;
  try {
    const [categories, all] = await Promise.all([api.categories(), api.tests()]);
    tests = all;
    const list = categories.flatMap((c) => c.examinations.map((e) => ({ code: e.code, category: c.name })));
    const details = await Promise.all(list.map((e) => api.examination(e.code)));
    exams = details.flatMap((d, i) => (d ? [trim(d, list[i].category)] : []));
  } catch {
    failed = true;
  }
  const papers = tests.filter((t) => t.kind === "previous_year");
  const mocks = tests.filter((t) => t.kind !== "previous_year");
  const pyqQuestions = papers.reduce((n, t) => n + t.question_count, 0);

  return (
    <>
      <section className="hero">
        <h1>Prepare for Agricultural Engineering exams</h1>
        <p className="lead">
          GATE AG, ICAR PG, BPSC, RPSC, UPPSC and other Agricultural Engineering exams in one place: the syllabus,
          previous-year papers and mock tests in the real exam pattern.
        </p>
        <div className="actions">
          <a className="button" href="#choose-exam">Choose your exam ↓</a>
          <Link className="button secondary" href="/signup">Create a free account</Link>
        </div>
        {!failed && (
          <div className="hero-stats">
            <div><b>{exams.length}</b><span>exams covered</span></div>
            <div><b>{papers.length}</b><span>previous-year papers</span></div>
            <div><b>{pyqQuestions.toLocaleString("en-IN")}</b><span>solved PYQs</span></div>
            <div><b>{mocks.length}</b><span>mock &amp; practice tests</span></div>
          </div>
        )}
      </section>

      <section>
        <h2>What we provide</h2>
        <div className="features">
          {FEATURES.map((f) => (
            <a className="card feature lift" key={f.title} href={f.href}>
              <span className="feature-icon" aria-hidden>{f.icon}</span>
              <h3>{f.title}</h3>
              <p className="muted small">{f.text}</p>
            </a>
          ))}
        </div>
      </section>

      {failed ? (
        <div className="notice">Exams and tests could not be loaded just now. Please refresh the page in a minute.</div>
      ) : (
        <ExamHub exams={exams} tests={tests} />
      )}

      <section className="home-section">
        <h2>How it works</h2>
        <ol className="steps">
          <li><b>Create a free account</b><span>Sign up with your name, email and mobile number.</span></li>
          <li><b>Pick your exam and a test</b><span>A previous-year paper, a full-length mock or a topic test.</span></li>
          <li><b>Take it like the real exam</b><span>Timer, question palette, mark for review, negative marking.</span></li>
          <li><b>Review and improve</b><span>Answers with solutions, and your strong and weak topics.</span></li>
        </ol>
      </section>
      <BackToTop />
    </>
  );
}

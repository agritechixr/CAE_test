import Link from "next/link";
import MockTestPicker from "@/components/MockTestPicker";
import { api, type ExamCategory, type PublicTest } from "@/lib/api";

export const dynamic = "force-dynamic";

/** "2023 · Paper II" from a paper's year and title. */
function paperLabel(t: PublicTest) {
  const part = t.title.match(/Paper\s+([IVX]+|\d+)\b/);
  return `${t.pyq_year ?? ""}${part ? ` · Paper ${part[1]}` : ""}`;
}

const FEATURES = [
  {
    icon: "📘",
    title: "Syllabus and exam pattern",
    text: "Official syllabus of every exam, topic by topic, with the number of questions, marks, time and negative marking.",
  },
  {
    icon: "📝",
    title: "Previous-year papers (PYQ)",
    text: "Real papers of past years as timed tests in the exam's own pattern, with the answer and a worked solution for every question.",
  },
  {
    icon: "⏱",
    title: "Mock tests",
    text: "Full-length tests in the exam pattern, and short topic-wise tests to practise one subject at a time.",
  },
  {
    icon: "📊",
    title: "Result and analysis",
    text: "Score, section-wise marks, strong and weak topics, progress over your attempts, and a review of every question.",
  },
];

export default async function Home() {
  let categories: ExamCategory[] = [];
  let tests: PublicTest[] = [];
  let failed = false;
  try {
    [categories, tests] = await Promise.all([api.categories(), api.tests()]);
  } catch {
    failed = true;
  }
  const exams = categories.flatMap((c) => c.examinations.map((e) => ({ ...e, category: c.name })));
  const papers = tests.filter((t) => t.kind === "previous_year");
  const mocks = tests.filter((t) => t.kind !== "previous_year");
  const pyqQuestions = papers.reduce((n, t) => n + t.question_count, 0);

  return (
    <>
      {/* 1. What we provide */}
      <section className="hero">
        <h1>Prepare for Agricultural Engineering exams</h1>
        <p className="lead">
          Everything for GATE AG, ICAR PG, BPSC, RPSC, UPPSC and other Agricultural Engineering exams in one place:
          the syllabus, previous-year papers and mock tests in the real exam pattern.
        </p>
        <div className="actions">
          <a className="button" href="#mock-tests">Take a mock test</a>
          <a className="button secondary" href="#syllabus">Syllabus &amp; previous-year papers</a>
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
            <div className="card feature" key={f.title}>
              <span className="feature-icon" aria-hidden>{f.icon}</span>
              <h3>{f.title}</h3>
              <p className="muted small">{f.text}</p>
            </div>
          ))}
        </div>
      </section>

      {failed && <div className="notice">Tests could not be loaded just now. Please refresh the page in a minute.</div>}

      {/* 2. Syllabus and previous-year papers, exam by exam */}
      <section id="syllabus" className="home-section">
        <div className="section-head">
          <span className="section-no">1</span>
          <div>
            <h2>Syllabus &amp; previous-year papers</h2>
            <p className="muted">Pick your exam: read its syllabus and pattern, then attempt its past papers as timed tests.</p>
          </div>
        </div>
        <div className="grid two">
          {exams.map((e) => {
            const own = papers.filter((t) => t.exam_code === e.code);
            return (
              <div className="card exam-card" key={e.code}>
                <div className="row-between">
                  <h3>{e.short_name}</h3>
                  <span className="badge">{e.category}</span>
                </div>
                <div className="muted small">{e.name}{e.conducting_body && <> · {e.conducting_body}</>}</div>
                <p><Link href={`/exams/${e.code}`}>📘 Syllabus &amp; exam pattern →</Link></p>
                <div className="pyq-block">
                  <span className="step-label">Previous-year papers</span>
                  {own.length > 0 ? (
                    <div className="year-chips">
                      {own.map((t) => (
                        <Link key={t.slug} className="year-chip" href={`/student/tests/${t.slug}`}
                              title={`${t.title}: ${t.question_count} questions, ${t.duration_minutes} min`}>
                          {paperLabel(t)}
                        </Link>
                      ))}
                    </div>
                  ) : (
                    <p className="muted small">Coming soon.</p>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </section>

      {/* 3. Mock tests by exam: full-length or topic-wise */}
      <section id="mock-tests" className="home-section">
        <div className="section-head">
          <span className="section-no">2</span>
          <div>
            <h2>Mock tests</h2>
            <p className="muted">Choose your exam, then a full-length test or a topic-wise test.</p>
          </div>
        </div>
        <MockTestPicker exams={exams.map(({ code, short_name, name }) => ({ code, short_name, name }))} tests={tests} />
      </section>

      <section className="home-section">
        <h2>How it works</h2>
        <ol className="steps">
          <li><b>Create a free account</b><span>Sign up with your name, email and mobile number.</span></li>
          <li><b>Pick your exam and a test</b><span>A previous-year paper, a full-length mock or a topic test.</span></li>
          <li><b>Take it like the real exam</b><span>Timer, question palette, mark for review, negative marking.</span></li>
          <li><b>Review and improve</b><span>Answers with solutions, and your strong and weak topics.</span></li>
        </ol>
        <p><Link className="button" href="/signup">Create a free account</Link></p>
      </section>
    </>
  );
}

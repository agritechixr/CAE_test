"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import type { PublicPack, PublicTest } from "@/lib/api";
import { rupees } from "@/lib/series";

type Kind = "all" | "previous_year" | "full_length" | "topic";
const STORE = "home-exam"; // the exam chosen on the home page
const KINDS: { key: Kind; label: string }[] = [
  { key: "all", label: "All tests" },
  { key: "previous_year", label: "📝 Previous-year papers" },
  { key: "full_length", label: "📄 Full-length mocks" },
  { key: "topic", label: "🎯 Topic-wise tests" },
];
const KIND_BADGE: Record<PublicTest["kind"], string> = {
  previous_year: "Previous-year paper", full_length: "Full-length mock", subject_wise: "Subject test", topic_wise: "Topic test",
};
const num = (v: string) => Number(v).toString();
const kindOf = (t: PublicTest): Kind => (t.kind === "topic_wise" || t.kind === "subject_wise" ? "topic" : t.kind);
const short = (title: string) => title.replace(/ previous-year paper$/, "").replace(/ practice test \(.+\)$/, "");

/** Every test with its free demo and the pack that unlocks the full test, exam by exam. */
export default function DemoBrowser({ exams, tests, packs }: {
  exams: { code: string; short_name: string }[]; tests: PublicTest[]; packs: PublicPack[];
}) {
  const withTests = exams.filter((e) => tests.some((t) => t.exam_code === e.code));
  const [code, setCode] = useState(withTests[0]?.code ?? "");
  const [kind, setKind] = useState<Kind>("all");

  useEffect(() => {
    const saved = window.localStorage.getItem(STORE);
    if (saved && withTests.some((e) => e.code === saved)) setCode(saved);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const choose = (c: string) => {
    setCode(c);
    setKind("all");
    window.localStorage.setItem(STORE, c);
  };

  const own = tests.filter((t) => t.exam_code === code);
  const shown = own.filter((t) => kind === "all" || kindOf(t) === kind);
  const pack = packs.find((p) => p.exam_code === code && !p.is_free) ?? packs.find((p) => p.exam_code === code);
  const demos = own.filter((t) => t.demo).length;
  const exam = exams.find((e) => e.code === code);
  const others = exams.filter((e) => !withTests.includes(e));

  if (!exam) return <p className="muted">Demo tests will appear here soon.</p>;

  return (
    <>
      <div className="exam-picker">
        <span className="step-label">Choose your exam</span>
        <div className="exam-chips" role="tablist" aria-label="Examination">
          {withTests.map((e) => (
            <button key={e.code} role="tab" aria-selected={e.code === code}
                    className={`chip big${e.code === code ? " active" : ""}`} onClick={() => choose(e.code)}>
              {e.short_name}
              <span className="chip-count">{tests.filter((t) => t.exam_code === e.code).length}</span>
            </button>
          ))}
        </div>
        {others.length > 0 && (
          <p className="muted small picker-note">Coming soon: {others.map((e) => e.short_name).join(", ")}.</p>
        )}
      </div>

      <div key={code} className="fade-in">
        {pack && (
          <div className="pack-card">
            <div>
              <span className="step-label">Unlock every full test</span>
              <h2>{pack.title}</h2>
              <p className="muted small">
                {pack.test_count} full tests · valid {pack.validity_days >= 365 ? `${Math.round(pack.validity_days / 365)} year` : `${pack.validity_days} days`}
                {" "}· solutions and analysis · new {exam.short_name} tests added free
              </p>
            </div>
            <div className="pack-buy">
              <span className="pack-price">{pack.is_free ? "Free" : rupees(pack.price_paise)}</span>
              <Link className="button" href={`/series/${pack.slug}`}>Unlock all tests →</Link>
            </div>
          </div>
        )}

        <div className="compare-strip">
          <div><b>Free demo</b><span>{demos} demos · first taste of each test · score, answers and solutions</span></div>
          <div><b>Full test</b><span>Every question in the real pattern and time · full analysis · in the pack</span></div>
        </div>

        <div className="kind-tabs" role="tablist" aria-label="Type of test">
          {KINDS.map((k) => {
            const n = k.key === "all" ? own.length : own.filter((t) => kindOf(t) === k.key).length;
            return (
              <button key={k.key} role="tab" aria-selected={kind === k.key} disabled={n === 0}
                      className={`chip${kind === k.key ? " active" : ""}`} onClick={() => setKind(k.key)}>
                {k.label} <span className="chip-count">{n}</span>
              </button>
            );
          })}
        </div>

        <div key={kind} className="grid two fade-in">
          {shown.map((t) => (
            <div key={t.slug} className="card demo-card lift">
              <div className="row-between">
                <span className="badge">{KIND_BADGE[t.kind]}</span>
                {t.topic && <span className="muted small">{t.subject}</span>}
              </div>
              <h3>{t.kind === "previous_year" ? short(t.title) : t.topic ?? short(t.title)}</h3>

              {t.demo ? (
                <div className="demo-row free">
                  <div>
                    <b>🎁 Free demo</b>
                    <span>{t.demo.question_count} questions · {t.demo.duration_minutes} min</span>
                  </div>
                  <Link className="button small" href={`/student/tests/${t.demo.slug}`}>Try free</Link>
                </div>
              ) : (
                <div className="demo-row free"><div><b>Free test</b><span>Open to everyone</span></div></div>
              )}

              <div className="demo-row">
                <div>
                  <b>{t.is_free ? "✅ Full test" : "🔒 Full test"}</b>
                  <span>{t.question_count} questions · {num(t.total_marks)} marks · {t.duration_minutes} min</span>
                </div>
                {t.is_free ? (
                  <Link className="button small secondary" href={`/student/tests/${t.slug}`}>Start</Link>
                ) : t.unlock_with[0] ? (
                  <Link className="button small secondary" href={`/series/${t.unlock_with[0].slug}`}>
                    Unlock · {rupees(t.unlock_with[0].price_paise)}
                  </Link>
                ) : (
                  <span className="muted small">Coming soon</span>
                )}
              </div>
            </div>
          ))}
        </div>
        <p className="muted small">A free account is needed to take a test. Your demo results stay in your dashboard.</p>
      </div>
    </>
  );
}

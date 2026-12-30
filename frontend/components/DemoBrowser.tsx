"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import type { PublicPack, PublicTest } from "@/lib/api";
import { ApiError, auth } from "@/lib/auth";
import { useFreeOffer } from "@/lib/freeoffer";
import { rupees } from "@/lib/series";
import Icon, { type IconName } from "@/components/Icon";

type Section = "previous_year" | "full_length" | "topic";
const STORE = "home-exam"; // the exam chosen on the home page
const SECTIONS: { key: Section; icon: IconName; label: string; what: string }[] = [
  { key: "previous_year", icon: "scroll", label: "Previous-year paper", what: "a real past paper, timed like the exam" },
  { key: "full_length", icon: "file", label: "Full-length mock", what: "a complete paper in the current pattern" },
  { key: "topic", icon: "target", label: "Topic-wise test", what: "one subject or topic, for focused practice" },
];
const num = (v: string) => Number(v).toString();
const sectionOf = (t: PublicTest): Section => (t.kind === "topic_wise" || t.kind === "subject_wise" ? "topic" : t.kind);

/** After login: for each exam, its one free complete test in every section, and the pack for the rest. */
export default function DemoBrowser({ exams, tests, packs, signedIn }: {
  exams: { code: string; short_name: string }[]; tests: PublicTest[]; packs: PublicPack[]; signedIn: boolean;
}) {
  const [login, setLogin] = useState<"checking" | "out" | "in">(signedIn ? "checking" : "out");
  const offer = useFreeOffer();
  const withTests = exams.filter((e) => tests.some((t) => t.exam_code === e.code));
  const [code, setCode] = useState(withTests[0]?.code ?? "");

  useEffect(() => {
    auth.me().then(() => setLogin("in")).catch((err) => setLogin(err instanceof ApiError && err.status === 401 ? "out" : "in"));
    const saved = window.localStorage.getItem(STORE);
    if (saved && withTests.some((e) => e.code === saved)) setCode(saved);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  if (login === "checking") return <p className="muted">Loading…</p>;
  if (login === "out") {
    return (
      <div className="card auth-card free-login">
        <h2>Log in to take your free tests</h2>
        <p>
          Every exam has <b>one complete free test in each section</b>: a previous-year paper, a full-length mock and a
          topic-wise test, with your score, the answers, solutions and analysis. A free account is all you need.
        </p>
        <div className="actions">
          <Link className="button" href="/login?next=/demo">Log in</Link>
          <Link className="button secondary" href="/signup">Create a free account</Link>
        </div>
      </div>
    );
  }

  const choose = (c: string) => {
    setCode(c);
    window.localStorage.setItem(STORE, c);
  };
  const exam = exams.find((e) => e.code === code);
  if (!exam) return <p className="muted">Free tests will appear here soon.</p>;
  const own = tests.filter((t) => t.exam_code === code);
  const free = own.filter((t) => t.is_free);
  const paid = own.length - free.length;
  const pack = packs.find((p) => p.exam_code === code && !p.is_free) ?? packs.find((p) => p.exam_code === code);
  const others = exams.filter((e) => !withTests.includes(e));

  return (
    <>
      <div className="exam-picker">
        <span className="step-label">Choose your exam</span>
        <div className="exam-chips" role="tablist" aria-label="Examination">
          {withTests.map((e) => (
            <button key={e.code} role="tab" aria-selected={e.code === code}
                    className={`chip big${e.code === code ? " active" : ""}`} onClick={() => choose(e.code)}>
              {e.short_name}
              <span className="chip-count">{tests.filter((t) => t.exam_code === e.code && t.is_free).length} free</span>
            </button>
          ))}
        </div>
        {others.length > 0 && (
          <p className="muted small picker-note">Coming soon: {others.map((e) => e.short_name).join(", ")}.</p>
        )}
      </div>

      <div key={code} className="fade-in">
        <div className="grid free-sections">
          {SECTIONS.map((s) => {
            const mine = free.filter((t) => sectionOf(t) === s.key);
            return (
              <div key={s.key} className="card demo-card lift">
                <span className="badge free"><Icon name={s.icon} size={14} /> {s.label}</span>
                {mine.length === 0 ? (
                  <>
                    <h3 className="muted">Coming soon</h3>
                    <p className="muted small">The free {s.label.toLowerCase()} for {exam.short_name} is on its way.</p>
                  </>
                ) : mine.map((t) => (
                  <div key={t.slug}>
                    <h3>{t.kind === "previous_year" ? t.title.replace(/ previous-year paper$/, "") : t.topic ?? t.title}</h3>
                    <p className="muted small">{s.what}</p>
                    <div className="demo-row free">
                      <div>
                        <b><Icon name="gift" size={16} /> Free full test</b>
                        <span>{t.question_count} questions · {num(t.total_marks)} marks · {t.duration_minutes} min</span>
                      </div>
                      <Link className="button small" href={`/student/tests/${t.slug}`}>Start</Link>
                    </div>
                  </div>
                ))}
              </div>
            );
          })}
        </div>

        {pack && paid > 0 && (
          <div className="pack-card">
            <div>
              <span className="step-label">Want more practice?</span>
              <h2>{pack.title}</h2>
              <p className="muted small">
                {paid} more {exam.short_name} test{paid === 1 ? "" : "s"}{!offer && <> · valid {pack.validity_days >= 365 ? `${Math.round(pack.validity_days / 365)} year` : `${pack.validity_days} days`}</>}
                {" "}· solutions and analysis · new tests added free
              </p>
            </div>
            <div className="pack-buy">
              <span className="pack-price">{pack.is_free || offer ? "Free" : rupees(pack.price_paise)}</span>
              <Link className="button" href={`/series/${pack.slug}`}>{offer ? "Open all free" : "Unlock all tests"} →</Link>
            </div>
          </div>
        )}
        <p className="muted small">Your results stay in your dashboard.</p>
      </div>
    </>
  );
}

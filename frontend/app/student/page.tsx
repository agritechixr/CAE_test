"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { auth, type MyExams } from "@/lib/auth";
import { dateIN, daysLeft, noEndShown, series as seriesApi, type MyAccess } from "@/lib/series";
import Skeleton from "@/components/Skeleton";
import { TEST_TYPES, tabOf, tests as testApi, type Performance, type TestCard } from "@/lib/tests";
import { useRequireUser } from "@/lib/useUser";
import Icon from "@/components/Icon";
import NotifyButton from "@/components/NotifyButton";
import ReviewForm from "@/components/ReviewForm";

/** The student's home: one tile per part of the site, so each part has its own page. */
export default function StudentDashboard() {
  const { user } = useRequireUser();
  const [exams, setExams] = useState<MyExams | null>(null);
  const [tests, setTests] = useState<TestCard[] | null>(null);
  const [access, setAccess] = useState<MyAccess[]>([]);
  const [perf, setPerf] = useState<Performance | null>(null);

  useEffect(() => {
    if (!user) return;
    auth.myExams().then(setExams).catch(() => setExams({ primary_exam: null, examinations: [] }));
    testApi.list().then(setTests).catch(() => setTests([]));
    seriesApi.myAccess().then(setAccess).catch(() => setAccess([]));
    testApi.performance().then(setPerf).catch(() => setPerf(null));
  }, [user]);

  if (!user || !exams) {
    return (
      <>
        <div className="skeleton title" />
        <Skeleton count={4} />
        <div style={{ height: 24 }} />
        <Skeleton count={4} />
      </>
    );
  }
  const weak = (perf?.subjects ?? []).filter((s) => s.level === "weak" && s.accuracy != null)
    .sort((a, b) => (a.accuracy ?? 0) - (b.accuracy ?? 0))[0];
  // Only the email can be verified for now (mobile verification needs an SMS service), so only it is asked for.
  const unverified = [!user.email_verified && "email"].filter(Boolean);
  const running = (tests ?? []).filter((t) => t.in_progress_attempt);
  const taken = (tests ?? []).filter((t) => t.attempts > 0).length;
  const active = access.filter((a) => a.active);
  const soonest = active.filter((a) => !noEndShown(a)).map((a) => a.valid_until).sort()[0];

  return (
    <>
      <div className="page-head">
        <div>
          <h1>Welcome, {user.name.split(" ")[0]}</h1>
          <p className="muted">
            {exams.examinations.length === 0 ? "Choose your examinations to see their tests first."
              : <>Preparing for {exams.examinations.map((e, i) => (
                <span key={e.code}>{i > 0 && (i === exams.examinations.length - 1 ? " and " : ", ")}
                  <b>{e.short_name}</b>{e.code === exams.primary_exam && " (main)"}</span>))}.</>}
          </p>
        </div>
      </div>
      {user.home_path && user.home_label ? (
        <p className="continue-chip">
          <span className="muted small">Your paper</span>{" "}
          <Link href={user.home_path}><b>{user.home_label}</b> →</Link>
        </p>
      ) : (
        <p className="muted small">Tip: open your paper on the <Link href="/exams">Exams</Link> page and press
          {" "}<b>Make this my paper</b>. It will then open from here on every device.</p>
      )}

      {unverified.length > 0 && (
        <div className="notice">
          Your {unverified.join(" and ")} {unverified.length > 1 ? "are" : "is"} not verified yet.{" "}
          <Link href="/student/profile">Verify now</Link>
        </div>
      )}

      {running.length > 0 && (
        <div className="resume-bar">
          <b>Continue where you left off:</b>
          {running.map((t) => <Link key={t.slug} className="button small" href={`/student/test/${t.in_progress_attempt}`}>{t.title}</Link>)}
        </div>
      )}

      {perf && perf.tests_taken > 0 && (
        <div className="progress-strip">
          <div><Icon name="check" size={18} /><b>{perf.tests_taken}</b><span>test{perf.tests_taken === 1 ? "" : "s"} taken</span></div>
          <div><Icon name="chart" size={18} /><b>{perf.average_percentage ?? "—"}{perf.average_percentage != null && "%"}</b><span>average score</span></div>
          <div><Icon name="trend" size={18} /><b>{perf.best_percentage ?? "—"}{perf.best_percentage != null && "%"}</b><span>best score</span></div>
          {weak ? (
            <Link href="/student/performance" className="weak">
              <Icon name="flame" size={18} /><b>{weak.name}</b><span>needs work · {weak.accuracy}% correct · see analysis →</span>
            </Link>
          ) : (
            <Link href="/student/performance" className="weak ok"><Icon name="target" size={18} /><b>No weak subject yet</b><span>see full analysis →</span></Link>
          )}
        </div>
      )}
      {perf && perf.tests_taken === 0 && (
        <div className="progress-strip empty">
          <span>You have not taken a test yet. Start with a free one: every exam has a free test in each section.</span>
          <Link className="button small" href="/student/tests?status=free">See free tests</Link>
        </div>
      )}

      <NotifyButton compact />

      <h2>Practice</h2>
      <div className="hub">
        {TEST_TYPES.map((x) => {
          const list = (tests ?? []).filter((t) => tabOf(t.kind) === x.kind);
          if (tests && list.length === 0) return null;
          const done = list.filter((t) => t.attempts > 0).length;
          return (
            <Link key={x.kind} href={`/student/tests?type=${x.kind}`} className="hub-tile">
              <span className="hub-icon"><Icon name={x.icon} size={22} /></span>
              <span className="hub-title">{x.label}</span>
              <span className="hub-sub">{x.blurb}</span>
              <span className="hub-count">{tests === null ? "…" : `${list.length} test${list.length === 1 ? "" : "s"}${done ? ` · ${done} taken` : ""}`}</span>
            </Link>
          );
        })}
      </div>

      <h2>Your progress and account</h2>
      <div className="hub">
        <Link href="/student/performance" className="hub-tile">
          <span className="hub-icon"><Icon name="chart" size={22} /></span>
          <span className="hub-title">Results and progress</span>
          <span className="hub-sub">Scores, ranks, solutions and weak topics</span>
          <span className="hub-count">{taken ? `${taken} test${taken === 1 ? "" : "s"} taken` : "No tests taken yet"}</span>
        </Link>
        <Link href="/student/saved" className="hub-tile">
          <span className="hub-icon"><Icon name="star" size={22} /></span>
          <span className="hub-title">Saved questions</span>
          <span className="hub-sub">Questions you saved from results, to revise</span>
          <span className="hub-count">Open →</span>
        </Link>
        <Link href={active.length ? "/student/purchases" : "/series"} className="hub-tile">
          <span className="hub-icon"><Icon name="ticket" size={22} /></span>
          <span className="hub-title">Test series</span>
          <span className="hub-sub">{active.length ? active.map((a) => a.series_title).join(", ") : "Unlock every test of your exam"}</span>
          <span className={`hub-count${soonest && daysLeft(soonest) <= 7 ? " warn" : ""}`}>
            {soonest ? `Active until ${dateIN(soonest)}` : active.length ? "Active" : "See packs →"}
          </span>
        </Link>
        <Link href="/student/exams" className="hub-tile">
          <span className="hub-icon"><Icon name="building" size={22} /></span>
          <span className="hub-title">My examinations</span>
          <span className="hub-sub">Pattern and syllabus of each exam</span>
          <span className="hub-count">{exams.examinations.length ? `${exams.examinations.length} chosen · change` : "Choose now →"}</span>
        </Link>
        <Link href="/student/profile" className="hub-tile">
          <span className="hub-icon"><Icon name="user" size={22} /></span>
          <span className="hub-title">Profile</span>
          <span className="hub-sub">{user.email}</span>
          <span className="hub-count">Name, password, email and mobile</span>
        </Link>
      </div>

      <ReviewForm />
    </>
  );
}

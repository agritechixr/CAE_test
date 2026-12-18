"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { auth, type MyExams } from "@/lib/auth";
import { dateIN, daysLeft, series as seriesApi, type MyAccess } from "@/lib/series";
import { TEST_TYPES, tests as testApi, type TestCard } from "@/lib/tests";
import { useRequireUser } from "@/lib/useUser";

/** The student's home: one tile per part of the site, so each part has its own page. */
export default function StudentDashboard() {
  const { user } = useRequireUser();
  const [exams, setExams] = useState<MyExams | null>(null);
  const [tests, setTests] = useState<TestCard[] | null>(null);
  const [access, setAccess] = useState<MyAccess[]>([]);

  useEffect(() => {
    if (!user) return;
    auth.myExams().then(setExams).catch(() => setExams({ primary_exam: null, examinations: [] }));
    testApi.list().then(setTests).catch(() => setTests([]));
    seriesApi.myAccess().then(setAccess).catch(() => setAccess([]));
  }, [user]);

  if (!user || !exams) return <p className="muted">Loading…</p>;
  const unverified = [!user.email_verified && "email", !user.phone_verified && "mobile number"].filter(Boolean);
  const running = (tests ?? []).filter((t) => t.in_progress_attempt);
  const taken = (tests ?? []).filter((t) => t.attempts > 0).length;
  const active = access.filter((a) => a.active);
  const soonest = active.map((a) => a.valid_until).sort()[0];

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

      <h2>Practice</h2>
      <div className="hub">
        {TEST_TYPES.map((x) => {
          const list = (tests ?? []).filter((t) => t.kind === x.kind);
          if (tests && list.length === 0) return null;
          const done = list.filter((t) => t.attempts > 0).length;
          return (
            <Link key={x.kind} href={`/student/tests?type=${x.kind}`} className="hub-tile">
              <span className="hub-icon" aria-hidden="true">{x.icon}</span>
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
          <span className="hub-icon" aria-hidden="true">📊</span>
          <span className="hub-title">Results and progress</span>
          <span className="hub-sub">Scores, ranks, solutions and weak topics</span>
          <span className="hub-count">{taken ? `${taken} test${taken === 1 ? "" : "s"} taken` : "No tests taken yet"}</span>
        </Link>
        <Link href={active.length ? "/student/purchases" : "/series"} className="hub-tile">
          <span className="hub-icon" aria-hidden="true">🎟️</span>
          <span className="hub-title">Test series</span>
          <span className="hub-sub">{active.length ? active.map((a) => a.series_title).join(", ") : "Unlock every test of your exam"}</span>
          <span className={`hub-count${soonest && daysLeft(soonest) <= 7 ? " warn" : ""}`}>
            {active.length ? `Active until ${dateIN(soonest)}` : "See packs →"}
          </span>
        </Link>
        <Link href="/student/exams" className="hub-tile">
          <span className="hub-icon" aria-hidden="true">🏛️</span>
          <span className="hub-title">My examinations</span>
          <span className="hub-sub">Pattern and syllabus of each exam</span>
          <span className="hub-count">{exams.examinations.length ? `${exams.examinations.length} chosen · change` : "Choose now →"}</span>
        </Link>
        <Link href="/student/profile" className="hub-tile">
          <span className="hub-icon" aria-hidden="true">👤</span>
          <span className="hub-title">Profile</span>
          <span className="hub-sub">{user.email}</span>
          <span className="hub-count">Name, password, email and mobile</span>
        </Link>
      </div>
    </>
  );
}

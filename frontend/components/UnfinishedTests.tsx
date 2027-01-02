"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { AUTH_CHANGED } from "@/lib/auth";
import { tests, type UnfinishedTest } from "@/lib/tests";

const SHOWN_KEY = "agri:resume-shown";

function timeLeft(seconds: number): string {
  const m = Math.max(0, Math.round(seconds / 60));
  if (m < 60) return `${m} min`;
  return `${Math.floor(m / 60)} h ${m % 60} min`;
}

function Row({ t, onPick }: { t: UnfinishedTest; onPick?: () => void }) {
  return (
    <li>
      <div>
        <b>{t.title}</b>
        <span className="muted"> · {t.exam_name}</span>
        <div className="muted small">
          {t.paused ? "Paused" : "Running"} · {timeLeft(t.seconds_left)} left · {t.answered} of {t.question_count} answered
        </div>
      </div>
      <Link href={`/student/test/${t.attempt_id}`} className="button" onClick={onPick}>Resume</Link>
    </li>
  );
}

/** After login (once per browser session, and again for a test left since): "You have a test to finish". */
export function ResumePrompt({ signedIn }: { signedIn: boolean }) {
  const [list, setList] = useState<UnfinishedTest[]>([]);
  const pathname = usePathname();
  const onTestPage = pathname.startsWith("/student/test/");

  useEffect(() => {
    const check = () => tests.unfinished().then((found) => {
      const ids = found.map((t) => t.attempt_id).sort().join(",");
      let shown: string | null = null;
      try { shown = sessionStorage.getItem(SHOWN_KEY); } catch { /* private mode */ }
      if (found.length && ids !== shown) setList(found);
    }).catch(() => setList([])); // not logged in (or logged out), or offline: nothing to offer
    const onLogin = () => {
      try { sessionStorage.removeItem(SHOWN_KEY); } catch { /* ignore */ }
      check();
    };
    if (signedIn) check();
    window.addEventListener(AUTH_CHANGED, onLogin);
    return () => window.removeEventListener(AUTH_CHANGED, onLogin);
  }, [signedIn]);

  if (!list.length || onTestPage) return null;
  const close = () => {
    try { sessionStorage.setItem(SHOWN_KEY, list.map((t) => t.attempt_id).sort().join(",")); } catch { /* ignore */ }
    setList([]);
  };
  return (
    <div className="modal-backdrop" role="presentation" onClick={(e) => { if (e.target === e.currentTarget) close(); }}>
      <div className="modal resume-prompt" role="dialog" aria-modal="true" aria-labelledby="resume-title">
        <h2 id="resume-title">{list.length === 1 ? "You have a test to finish" : `You have ${list.length} tests to finish`}</h2>
        <p className="muted">You left without submitting. Your answers are saved and the timer stopped when you left:
          continue where you were.</p>
        <ul className="unfinished-list">{list.map((t) => <Row key={t.attempt_id} t={t} onPick={close} />)}</ul>
        <div className="actions">
          <button type="button" className="button secondary" onClick={close}>Later</button>
        </div>
      </div>
    </div>
  );
}

/** At the top of an exam's pages: the student's unfinished tests of that exam. Nothing for visitors. */
export function UnfinishedBanner({ exam }: { exam: string }) {
  const [list, setList] = useState<UnfinishedTest[]>([]);
  useEffect(() => {
    tests.unfinished(exam).then(setList).catch(() => setList([]));
  }, [exam]);
  if (!list.length) return null;
  return (
    <section className="card unfinished-banner" aria-label="Unfinished tests">
      <h2>Continue your {list.length === 1 ? "test" : "tests"}</h2>
      <ul className="unfinished-list">{list.map((t) => <Row key={t.attempt_id} t={t} />)}</ul>
    </section>
  );
}

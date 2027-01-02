"use client";

import { useParams, useRouter } from "next/navigation";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import Calculator from "@/components/Calculator";
import NumPad from "@/components/NumPad";
import ExamGuard, { enterFullscreen } from "@/components/ExamGuard";
import MathText from "@/components/MathText";
import ReportQuestion from "@/components/ReportQuestion";
import { ApiError } from "@/lib/auth";
import { tests, type AnswerPayload, type MyReport, type Paper, type PaperQuestion } from "@/lib/tests";
import Icon from "@/components/Icon";

const LETTERS = "ABCDEFGH";
const SAVE_EVERY_MS = 5000;

type Answer = {
  selected: number[];
  nat_value: string | null;
  marked_for_review: boolean;
  visited: boolean;
  time_spent_seconds: number;
  seq: number;
};

type Stored = { answers: Record<number, Answer>; dirty: number[]; seq: number };

const blank = (): Answer => ({ selected: [], nat_value: null, marked_for_review: false, visited: false, time_spent_seconds: 0, seq: 0 });
const answered = (a?: Answer) => !!a && (a.selected.length > 0 || (a.nat_value ?? "").trim() !== "");

type PaletteState = "not_visited" | "not_answered" | "answered" | "marked" | "answered_marked";
function stateOf(a?: Answer): PaletteState {
  if (!a || !a.visited) return answered(a) ? (a!.marked_for_review ? "answered_marked" : "answered") : "not_visited";
  if (a.marked_for_review) return answered(a) ? "answered_marked" : "marked";
  return answered(a) ? "answered" : "not_answered";
}
const STATE_LABEL: Record<PaletteState, string> = {
  answered: "Answered",
  not_answered: "Not answered",
  not_visited: "Not visited",
  marked: "Marked for review",
  answered_marked: "Answered and marked (will be evaluated)",
};

function clockText(ms: number) {
  const s = Math.max(0, Math.floor(ms / 1000));
  const p = (n: number) => String(n).padStart(2, "0");
  return `${p(Math.floor(s / 3600))}:${p(Math.floor((s % 3600) / 60))}:${p(s % 60)}`;
}

export default function ExamScreen() {
  const { attemptId } = useParams<{ attemptId: string }>();
  const router = useRouter();
  const storageKey = `attempt:${attemptId}`;

  const [paper, setPaper] = useState<Paper | null>(null);
  const [answers, setAnswers] = useState<Record<number, Answer>>({});
  const [current, setCurrent] = useState(0);
  const [remaining, setRemaining] = useState<number | null>(null);
  const [saveState, setSaveState] = useState<"saved" | "saving" | "offline">("saved");
  // The server paused the test because this page had not been heard from for a while (closed, asleep, offline).
  const [wasAway, setWasAway] = useState(false);
  const reloading = useRef(false);
  const showPausedRef = useRef<() => void>(() => {});
  const [error, setError] = useState<string | null>(null);
  const [confirming, setConfirming] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [paletteOpen, setPaletteOpen] = useState(false);
  const [reports, setReports] = useState<Record<number, MyReport>>({});
  const [sectionLeft, setSectionLeft] = useState<number | null>(null);
  const [banks, setBanks] = useState<number[] | null>(null); // separately timed tests: ms left per section
  const [switching, setSwitching] = useState<number | null>(null);
  const [pausing, setPausing] = useState<"pausing" | "resuming" | null>(null);
  const [calcOpen, setCalcOpen] = useState(false);
  // Hindi medium: the language the student reads the paper in (kept on this device for the next test).
  const [lang, setLang] = useState<"en" | "hi">("en");
  useEffect(() => { if (localStorage.getItem("exam-lang") === "hi") setLang("hi"); }, []);
  const chooseLang = (l: "en" | "hi") => { setLang(l); localStorage.setItem("exam-lang", l); };

  // Refs hold the latest values for timers and the save loop.
  const answersRef = useRef(answers);
  const dirty = useRef<Set<number>>(new Set());
  const versions = useRef<Map<number, number>>(new Map()); // bumped on every change to a question
  const seq = useRef(0);
  const offset = useRef(0); // server clock - browser clock
  const deadline = useRef(0);
  const currentId = useRef<number | null>(null);
  const saving = useRef(false);
  const finished = useRef(false);
  const sectionDeadline = useRef<number | null>(null); // separately timed tests: when the open section's time runs out
  const bankLeft = useRef<number[] | null>(null); // seconds left per section, as the server last said
  const advancing = useRef(false);

  const persist = useCallback(() => {
    const data: Stored = { answers: answersRef.current, dirty: [...dirty.current], seq: seq.current };
    try { localStorage.setItem(storageKey, JSON.stringify(data)); } catch { /* storage full or blocked */ }
  }, [storageKey]);

  const update = useCallback((qid: number, changes: Partial<Answer>, markDirty = true) => {
    const next = { ...answersRef.current, [qid]: { ...(answersRef.current[qid] ?? blank()), ...changes } };
    answersRef.current = next;
    setAnswers(next);
    if (markDirty) {
      dirty.current.add(qid);
      versions.current.set(qid, (versions.current.get(qid) ?? 0) + 1);
    }
    persist();
  }, [persist]);

  const goToResult = useCallback(() => {
    finished.current = true;
    try { localStorage.removeItem(storageKey); } catch { /* ignore */ }
    router.replace(`/student/results/${attemptId}`);
  }, [attemptId, router, storageKey]);

  /** Everything that changed since the last save, plus the current question's time. */
  const outgoing = useCallback((): AnswerPayload[] => {
    const ids = new Set(dirty.current);
    if (currentId.current != null) ids.add(currentId.current);
    return [...ids].map((qid) => {
      const a = answersRef.current[qid] ?? blank();
      seq.current += 1;
      a.seq = seq.current;
      return { question_id: qid, selected: a.selected, nat_value: a.nat_value, marked_for_review: a.marked_for_review,
               visited: a.visited, time_spent_seconds: a.time_spent_seconds, seq: a.seq };
    });
  }, []);

  const flush = useCallback(async () => {
    if (saving.current || finished.current || !paper || paper.paused) return;
    const batch = outgoing();
    if (batch.length === 0) return;
    saving.current = true;
    setSaveState("saving");
    const sentVersion = new Map(batch.map((b) => [b.question_id, versions.current.get(b.question_id) ?? 0]));
    try {
      const res = await tests.save(attemptId, batch);
      offset.current = new Date(res.server_time).getTime() - Date.now();
      deadline.current = new Date(res.deadline_at).getTime();
      if (res.section_deadline_at) sectionDeadline.current = new Date(res.section_deadline_at).getTime();
      if (res.section_left_seconds) bankLeft.current = res.section_left_seconds;
      // Keep questions changed while this save was in flight.
      for (const [qid, version] of sentVersion) {
        if ((versions.current.get(qid) ?? 0) === version) dirty.current.delete(qid);
      }
      persist();
      setSaveState("saved");
    } catch (err) {
      if (err instanceof ApiError && err.status === 409) {
        goToResult(); // time is up or already submitted
        return;
      }
      if (err instanceof ApiError && err.status === 423) {
        showPausedRef.current(); // paused while this page was away: show the paused screen
        return;
      }
      setSaveState("offline"); // answers stay on this device and are sent on the next try
    } finally {
      saving.current = false;
    }
  }, [attemptId, goToResult, outgoing, paper, persist]);

  const submit = useCallback(async (auto: boolean) => {
    if (finished.current || reloading.current) return;
    setSubmitting(true);
    setError(null);
    try {
      await tests.submit(attemptId, outgoing());
      goToResult();
    } catch (err) {
      if (err instanceof ApiError && (err.status === 409 || err.status === 404)) {
        goToResult();
        return;
      }
      setSubmitting(false);
      if (err instanceof ApiError && err.status === 423) {
        showPausedRef.current(); // time ran out while this page was away: the server paused the test instead
        return;
      }
      setError(auto
        ? "Time is up, but the connection failed. Your saved answers will be submitted automatically; reconnect and reload."
        : "Could not submit. Check your connection and try again: your answers are kept on this device.");
    }
  }, [attemptId, goToResult, outgoing]);

  /** Show a paper from the server (first load, or another section of a separately timed test) and restore
   *  anything this browser saved but the server has not received. */
  const applyPaper = useCallback((p: Paper) => {
      if (p.status !== "in_progress") {
        goToResult();
        return;
      }
      offset.current = new Date(p.server_time).getTime() - Date.now();
      deadline.current = new Date(p.deadline_at).getTime();
      sectionDeadline.current = p.section_deadline_at ? new Date(p.section_deadline_at).getTime() : null;
      bankLeft.current = p.section_left_seconds ?? null;
      advancing.current = false;
      const merged: Record<number, Answer> = {};
      let maxSeq = seq.current;
      for (const r of p.responses) {
        merged[r.question_id] = { selected: r.selected, nat_value: r.nat_value, marked_for_review: r.marked_for_review,
                                  visited: r.visited, time_spent_seconds: r.time_spent_seconds, seq: r.seq };
        maxSeq = Math.max(maxSeq, r.seq);
      }
      try {
        const stored = JSON.parse(localStorage.getItem(storageKey) ?? "null") as Stored | null;
        if (stored) {
          for (const qid of stored.dirty) {
            if (stored.answers[qid] && p.questions.some((q) => q.id === Number(qid))) {
              merged[qid] = stored.answers[qid];
              dirty.current.add(Number(qid));
            }
          }
          maxSeq = Math.max(maxSeq, stored.seq);
        }
      } catch { /* ignore a damaged backup */ }
      seq.current = maxSeq;
      answersRef.current = merged;
      setAnswers(merged);
      const firstUnvisited = p.questions.findIndex((q) => !merged[q.id]?.visited);
      setCurrent(firstUnvisited > 0 ? firstUnvisited : 0);
      setPaper(p);
  }, [goToResult, storageKey]);

  /** The server says the test is paused: load it again, so the paused screen shows. Unsaved answers stay. */
  const showPaused = useCallback(async () => {
    if (reloading.current) return;
    reloading.current = true;
    persist();
    try {
      const p = await tests.paper(attemptId);
      setWasAway(true);
      applyPaper(p);
    } catch {
      setSaveState("offline");
    } finally {
      reloading.current = false;
    }
  }, [applyPaper, attemptId, persist]);
  useEffect(() => { showPausedRef.current = showPaused; }, [showPaused]);

  useEffect(() => {
    tests.paper(attemptId).then((p) => {
      applyPaper(p);
      tests.myReports(attemptId).then((rs) => setReports(Object.fromEntries(rs.map((r) => [r.question_id, r])))).catch(() => {});
    }).catch((err) => setError(err instanceof ApiError ? err.message : "Could not load the test."));
  }, [attemptId, applyPaper]);

  /** Separately timed tests: open section `to` (the student chose it; the open section's clock stops), or,
   *  with `to` null, reload after the open section's time ran out (the server has opened the next one). */
  const openSectionAt = useCallback(async (to: number | null) => {
    if (advancing.current || finished.current) return;
    advancing.current = true;
    setSwitching(to);
    try {
      let p: Paper;
      if (to == null) {
        await flush(); // late answers to the section just closed are still accepted for a minute
        p = await tests.paper(attemptId);
      } else {
        const batch = outgoing();
        const sentVersion = new Map(batch.map((b) => [b.question_id, versions.current.get(b.question_id) ?? 0]));
        p = await tests.switchSection(attemptId, to, batch);
        for (const [qid, version] of sentVersion) {
          if ((versions.current.get(qid) ?? 0) === version) dirty.current.delete(qid);
        }
        persist();
      }
      setError(null);
      applyPaper(p);
    } catch (err) {
      advancing.current = false;
      if (err instanceof ApiError && err.status === 409 && to != null && !/submitted|Time is up/.test(err.message)) {
        setError(err.message); // that section's time is used up
        return;
      }
      if (err instanceof ApiError && err.status === 409) {
        goToResult();
        return;
      }
      setError("Could not open the section. Check your connection and try again.");
    } finally {
      setSwitching(null);
    }
  }, [applyPaper, attemptId, flush, goToResult, outgoing, persist]);

  /** Pause: send everything not yet saved, then the server stops the clock. Resume starts it again. */
  const pauseTest = useCallback(async () => {
    if (finished.current || pausing) return;
    setPausing("pausing");
    setCalcOpen(false);
    try {
      const batch = outgoing();
      const sentVersion = new Map(batch.map((b) => [b.question_id, versions.current.get(b.question_id) ?? 0]));
      const p = await tests.pause(attemptId, batch);
      for (const [qid, version] of sentVersion) {
        if ((versions.current.get(qid) ?? 0) === version) dirty.current.delete(qid);
      }
      persist();
      setError(null);
      applyPaper(p);
    } catch (err) {
      if (err instanceof ApiError && err.status === 409 && /pauses/.test(err.message)) {
        setError(err.message + " The timer is still running.");
        setPaper((p) => (p ? { ...p, pauses_left: 0 } : p));
        return;
      }
      if (err instanceof ApiError && err.status === 409) { goToResult(); return; }
      setError("Could not pause the test. Check your connection and try again: the timer is still running.");
    } finally {
      setPausing(null);
    }
  }, [applyPaper, attemptId, goToResult, outgoing, pausing, persist]);

  const resumeTest = useCallback(async () => {
    setPausing("resuming");
    enterFullscreen(); // only allowed inside the click
    try {
      const p = await tests.resume(attemptId);
      setError(null);
      setWasAway(false);
      applyPaper(p);
    } catch (err) {
      if (err instanceof ApiError && err.status === 409) { goToResult(); return; }
      setError("Could not resume the test. Check your connection and try again.");
    } finally {
      setPausing(null);
    }
  }, [applyPaper, attemptId, goToResult]);

  const question: PaperQuestion | undefined = paper?.questions[current];

  // Mark the shown question as visited.
  useEffect(() => {
    if (!question) return;
    currentId.current = question.id;
    if (!answersRef.current[question.id]?.visited) update(question.id, { visited: true });
  }, [question, update]);

  // One-second tick: timer, time on the current question, automatic submission.
  useEffect(() => {
    if (!paper || paper.paused) return; // the clock stands still while paused
    const timer = setInterval(() => {
      const now = Date.now() + offset.current;
      const left = deadline.current - now;
      setRemaining(left);
      if (sectionDeadline.current != null) {
        const sLeft = sectionDeadline.current - now;
        setSectionLeft(sLeft);
        const open = paper.current_section ?? 0;
        if (bankLeft.current) setBanks(bankLeft.current.map((s, i) => (i === open ? Math.max(0, sLeft) : s * 1000)));
        // The open section's time ran out but the test goes on: the server has opened the next section with time.
        if (sLeft <= 0 && left > 1500 && !finished.current) openSectionAt(null);
      }
      const qid = currentId.current;
      if (qid != null && document.visibilityState === "visible") {
        const a = answersRef.current[qid] ?? blank();
        answersRef.current = { ...answersRef.current, [qid]: { ...a, time_spent_seconds: a.time_spent_seconds + 1 } };
      }
      if (left <= 0 && !finished.current) submit(true);
    }, 1000);
    const saver = setInterval(() => { flush(); }, SAVE_EVERY_MS);
    const online = () => flush();
    const leave = (e: BeforeUnloadEvent) => {
      persist();
      if (dirty.current.size && !finished.current) e.preventDefault();
    };
    window.addEventListener("online", online);
    window.addEventListener("beforeunload", leave);
    return () => {
      clearInterval(timer);
      clearInterval(saver);
      window.removeEventListener("online", online);
      window.removeEventListener("beforeunload", leave);
    };
  }, [paper, flush, submit, persist, openSectionAt]);

  const counts = useMemo(() => {
    const c: Record<PaletteState, number> = { answered: 0, not_answered: 0, not_visited: 0, marked: 0, answered_marked: 0 };
    for (const q of paper?.questions ?? []) c[stateOf(answers[q.id])] += 1;
    return c;
  }, [answers, paper]);

  if (error && !paper) return <p className="error">{error}</p>;
  if (paper?.paused) {
    const leftMs = new Date(paper.deadline_at).getTime() - new Date(paper.paused_at ?? paper.server_time).getTime();
    const sectionsLeft = paper.section_left_seconds;
    return (
      <div className="exam-paused card" role="region" aria-labelledby="paused-title">
        <h1 id="paused-title"><Icon name="pause" size={26} /> Test paused</h1>
        <p><b>{paper.test_title}</b> · {paper.exam_name}</p>
        {wasAway && <p className="notice" role="status">You were away from the test for a while, so we paused it for
          you. The timer stopped when you left.</p>}
        <p>The timer is stopped and your answers are saved. Resume now, or come back later from <b>My tests</b>:
          the test continues where you left it.</p>
        <table>
          <tbody>
            <tr><th>Time left</th><td>{clockText(leftMs)}</td></tr>
            {paper.pauses_left != null && <tr><th>Pauses left</th><td>{paper.pauses_left}</td></tr>}
            {sectionsLeft && paper.sections.map((name, i) => (
              <tr key={name}><th>{name}</th><td>{clockText(sectionsLeft[i] * 1000)}</td></tr>
            ))}
          </tbody>
        </table>
        <div className="actions">
          <button type="button" className="button" disabled={pausing != null} onClick={resumeTest}>
            {pausing === "resuming" ? "Resuming…" : "▶ Resume test"}
          </button>
          <button type="button" className="button secondary" onClick={() => router.push("/student/tests")}>Go to My tests</button>
        </div>
        {error && <p className="error" role="alert">{error}</p>}
      </div>
    );
  }
  if (!paper || !question) return <p className="muted">Loading the test…</p>;

  const a = answers[question.id] ?? blank();
  const hindi = lang === "hi" ? question.hi ?? null : null;
  const go = (index: number) => {
    setCurrent(Math.max(0, Math.min(paper.questions.length - 1, index)));
    setPaletteOpen(false);
    flush();
  };
  const choose = (pos: number) => {
    if (question.type === "MCQ") update(question.id, { selected: a.selected[0] === pos ? [] : [pos] });
    else update(question.id, { selected: a.selected.includes(pos) ? a.selected.filter((p) => p !== pos) : [...a.selected, pos].sort() });
  };
  // Papers with a "not attempted" choice (BPSC): a question left blank loses marks, that choice does not.
  const hasSkip = paper.questions.some((q) => q.skip_position != null);
  const skipped = paper.questions.filter((q) => q.skip_position != null && answers[q.id]?.selected.includes(q.skip_position)).length;
  const blanks = paper.questions.filter((q) => q.skip_position != null && !answered(answers[q.id])).length;
  const sectionStart = (si: number) => paper.questions.findIndex((q) => q.section_index === si);
  const timed = paper.section_minutes != null && paper.current_section != null;
  const openSection = paper.current_section ?? 0;
  const shownLeft = timed ? sectionLeft : remaining;
  const low = shownLeft != null && shownLeft < (timed ? 2 : 5) * 60 * 1000;
  const gate = paper.exam_code === "GATE_AG";
  const pausesLeft = paper.pauses_left ?? null; // null: no limit
  const canPause = pausesLeft !== 0;

  return (
    <div className="exam-screen">
      <ExamGuard active onPause={canPause ? pauseTest : undefined} />
      {calcOpen && <Calculator onClose={() => setCalcOpen(false)} />}
      <header className="exam-top">
        <div>
          <b>{paper.test_title}</b>
          <div className="muted small">{paper.exam_name}</div>
        </div>
        <div className={`exam-timer${low ? " low" : ""}`} role="timer" aria-live={low ? "polite" : "off"}>
          <span className="muted small">{timed ? "Section time left" : "Time left"}</span>{" "}
          {shownLeft == null ? "--:--:--" : clockText(shownLeft)}
          {timed && <div className="muted small">Whole test: {remaining == null ? "--:--:--" : clockText(remaining)}</div>}
        </div>
        <div className="exam-tools">
          {(paper.hindi_questions ?? 0) > 0 && (
            <label className="exam-lang" title="Read the questions in English or Hindi. If they differ, the English version is final.">
              View in
              <select value={lang} onChange={(e) => chooseLang(e.target.value === "hi" ? "hi" : "en")}>
                <option value="en">English</option>
                <option value="hi">हिन्दी{(paper.hindi_questions ?? 0) < paper.questions.length
                  ? ` (${paper.hindi_questions}/${paper.questions.length} प्रश्न)` : ""}</option>
              </select>
            </label>
          )}
          {gate && (
            <button type="button" className={`button secondary small${calcOpen ? " active" : ""}`} aria-pressed={calcOpen}
                    onClick={() => setCalcOpen(!calcOpen)} title="Scientific calculator, as in the GATE exam"><Icon name="calculator" size={17} /> Calculator</button>
          )}
          <button type="button" className="button secondary small" disabled={pausing != null || !canPause}
                  onClick={pauseTest}
                  title={canPause
                    ? `Stop the timer and save your answers; resume later from My tests${pausesLeft === null ? "" : ` (${pausesLeft} pause${pausesLeft === 1 ? "" : "s"} left)`}`
                    : "You have used all the pauses for this test"}>
            {pausing === "pausing" ? "Pausing…" : <><Icon name="pause" size={16} /> Pause{pausesLeft === null ? "" : ` (${pausesLeft} left)`}</>}
          </button>
        </div>
        <span className={`save-state ${saveState}`} role="status">
          {saveState === "saved" ? "All answers saved" : saveState === "saving" ? "Saving…" : "Offline: answers kept on this device"}
        </span>
      </header>

      {timed ? (
        <nav className="exam-sections" aria-label="Sections (each has its own time)">
          {paper.sections.map((name, si) => {
            const left = banks?.[si] ?? (paper.section_left_seconds?.[si] ?? 0) * 1000;
            const open = si === openSection;
            const over = !open && left <= 0;
            return (
              <button key={name} type="button" className={`section-tab${open ? " active" : ""}`}
                aria-current={open ? "step" : undefined} disabled={over || switching != null}
                title={open ? "Open now: its clock is running" : over ? "This section's time is used up"
                  : "Switch to this section: the open section's clock stops and keeps its time"}
                onClick={() => { if (!open) openSectionAt(si); }}>
                <span>{over && <Icon name="timer" size={14} />}{over ? " " : ""}{name}</span>
                <span className="section-clock">{switching === si ? "Opening…" : over ? "Time over" : `${clockText(left)} left`}</span>
              </button>
            );
          })}
        </nav>
      ) : paper.sections.length > 1 && (
        <nav className="exam-sections" aria-label="Sections">
          {paper.sections.map((name, si) => (
            <button key={name} type="button" className={question.section_index === si ? "active" : undefined}
              onClick={() => go(sectionStart(si))}>{name}</button>
          ))}
        </nav>
      )}

      <div className="exam-body">
        <section className="exam-question" aria-labelledby="qhead">
          <div className="exam-qhead" id="qhead">
            <b>Question {question.number}</b>
            <span className="muted small">
              {question.type === "MCQ" ? "Single correct" : question.type === "MSQ" ? "One or more correct" : "Numerical answer"}
              {" · "}+{Number(question.marks)}{Number(question.negative_marks) > 0 && <>, −{Number(question.negative_marks)}</>}
              {Number(question.blank_marks ?? 0) > 0 && <> · wrong: 0 · left blank: −1/3</>}
            </span>
            <ReportQuestion key={question.id} attemptId={attemptId} questionId={question.id} number={question.number}
              report={reports[question.id]} onReported={(r) => setReports((all) => ({ ...all, [r.question_id]: r }))} />
          </div>
          {hindi && <p className="muted small exam-lang-note">हिन्दी अनुवाद · किसी अंतर की स्थिति में अंग्रेज़ी संस्करण मान्य होगा।</p>}
          {lang === "hi" && !question.hi && <p className="muted small exam-lang-note">This question is in English only.</p>}
          <MathText text={hindi ? hindi.stem : question.stem} className="exam-stem" lang={hindi ? "hi" : undefined} />

          {question.type === "NAT" ? (
            <div className="nat-answer">
              <label className="nat-input">
                Your answer{question.nat_unit ? ` (${question.nat_unit})` : ""}
                {/* GATE takes numerical answers from the on-screen keypad only; other exams also allow typing. */}
                <input inputMode={gate ? "none" : "decimal"} autoComplete="off" value={a.nat_value ?? ""} maxLength={20}
                  readOnly={gate} placeholder={gate ? "Use the keypad" : undefined}
                  onChange={(e) => {
                    const v = e.target.value.replace(/[^0-9.\-]/g, "");
                    if (/^-?\d*\.?\d*$/.test(v)) update(question.id, { nat_value: v || null });
                  }} />
              </label>
              <NumPad value={a.nat_value ?? ""} onChange={(v) => {
                if (/^-?\d*\.?\d*$/.test(v)) update(question.id, { nat_value: v || null });
              }} />
            </div>
          ) : (
            <div className="exam-options" role={question.type === "MCQ" ? "radiogroup" : "group"}>
              {question.options.map((o) => {
                const on = a.selected.includes(o.position);
                return (
                  <label key={o.position} className={`exam-option${on ? " chosen" : ""}`}>
                    <input type={question.type === "MCQ" ? "radio" : "checkbox"} name={`q${question.id}`} checked={on}
                      onChange={() => choose(o.position)} onClick={() => { if (question.type === "MCQ" && on) choose(o.position); }} />
                    <span className="option-letter">({LETTERS[o.position]})</span>
                    <MathText text={hindi?.options[o.position] ?? o.content} />
                  </label>
                );
              })}
              {question.skip_position != null && (() => {
                const pos = question.skip_position;
                const on = a.selected.includes(pos);
                return (
                  <label className={`exam-option${on ? " chosen" : ""}`}>
                    <input type="radio" name={`q${question.id}`} checked={on}
                      onChange={() => choose(pos)} onClick={() => { if (on) choose(pos); }} />
                    <span className="option-letter">({LETTERS[pos]})</span>
                    <span>{lang === "hi" ? "उत्तर नहीं देना चाहते (Not attempted)" : "Not attempted (I do not want to answer)"}</span>
                  </label>
                );
              })()}
            </div>
          )}

          <div className="exam-actions">
            <button type="button" className="button secondary" onClick={() => { update(question.id, { marked_for_review: !a.marked_for_review }); go(current + 1); }}>
              {a.marked_for_review ? "Unmark" : "Mark for review"} & next
            </button>
            <button type="button" className="button secondary" onClick={() => update(question.id, { selected: [], nat_value: null })}
              disabled={!answered(a)}>Clear response</button>
            <span className="spacer" />
            <button type="button" className="button secondary" onClick={() => go(current - 1)} disabled={current === 0}>Previous</button>
            <button type="button" className="button" onClick={() => go(current + 1)} disabled={current === paper.questions.length - 1}>Save & next</button>
          </div>
          {error && <p className="error" role="alert">{error}</p>}
        </section>

        <aside className={`exam-palette${paletteOpen ? " open" : ""}`} aria-label="Question palette">
          <ul className="palette-legend">
            {(Object.keys(STATE_LABEL) as PaletteState[]).map((s) => (
              <li key={s}><span className={`pq ${s}`} aria-hidden="true">{counts[s]}</span> {STATE_LABEL[s]}</li>
            ))}
          </ul>
          {paper.sections.map((name, si) => paper.questions.some((q) => q.section_index === si) && (
            <div key={name}>
              {paper.sections.length > 1 && <h3 className="small">{name}</h3>}
              <div className="palette-grid">
                {paper.questions.filter((q) => q.section_index === si).map((q) => {
                  const s = stateOf(answers[q.id]);
                  const index = paper.questions.indexOf(q);
                  return (
                    <button key={q.id} type="button" className={`pq ${s}${index === current ? " current" : ""}`}
                      aria-label={`Question ${q.number}: ${STATE_LABEL[s]}`} aria-current={index === current}
                      onClick={() => go(index)}>{q.number}</button>
                  );
                })}
              </div>
            </div>
          ))}
          <button type="button" className="button submit-button" onClick={() => { flush(); setConfirming(true); }}>Submit test</button>
        </aside>
      </div>
      <button type="button" className="button secondary palette-toggle" onClick={() => setPaletteOpen(!paletteOpen)}>
        {paletteOpen ? "Close palette" : "Question palette"}
      </button>

      {confirming && (
        <div className="modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="confirm-title">
          <div className="modal">
            <h2 id="confirm-title">Submit the test?</h2>
            {timed && <p className="muted small">Counts are for the open section, {paper.sections[openSection]}.</p>}
            <table>
              <tbody>
                <tr><th>Answered</th><td>{counts.answered + counts.answered_marked - skipped}</td></tr>
                {hasSkip && <tr><th>“Not attempted” chosen (no cut)</th><td>{skipped}</td></tr>}
                <tr><th>Marked for review (not answered)</th><td>{counts.marked}</td></tr>
                <tr><th>Not answered</th><td>{counts.not_answered + counts.not_visited}</td></tr>
                <tr><th>Time left</th><td>{remaining == null ? "—" : clockText(remaining)}</td></tr>
              </tbody>
            </table>
            {hasSkip && blanks > 0 && (
              <p className="notice"><b>{blanks} {blanks === 1 ? "question is" : "questions are"} left blank.</b> 1/3 mark is cut for each one.
                Choose the last option, “Not attempted”, if you do not want to answer.</p>
            )}
            <p className="muted">You cannot change your answers after submitting{timed ? ", and unused time in every section ends" : ""}.</p>
            <div className="actions">
              <button className="button" disabled={submitting} onClick={() => submit(false)}>{submitting ? "Submitting…" : "Yes, submit"}</button>
              <button className="button secondary" disabled={submitting} onClick={() => setConfirming(false)}>Back to the test</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

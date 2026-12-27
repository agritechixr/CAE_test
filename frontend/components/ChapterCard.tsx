"use client";

import { useState } from "react";
import { numbered } from "@/components/ExamTests";
import { TestActions, TestRow } from "@/components/PublicTests";
import type { PublicTest } from "@/lib/api";
import { inOrder, nextOf, partOf } from "@/lib/chapters";
import { useMine } from "@/lib/mine";
import { groupBy, shortTitle } from "@/lib/testnames";

/** One chapter as one card: how much is in it, how far the student is, and the next test. The list of all its tests,
 *  part by part, opens below. */
export default function ChapterCard({ title, tests, names }: { title: string; tests: PublicTest[]; names: string[] }) {
  const mine = useMine();
  const [open, setOpen] = useState(false);
  const sorted = [...tests].sort(inOrder);
  const card = (t: PublicTest) => mine?.cards.get(t.slug);
  const done = sorted.filter((t) => (card(t)?.attempts ?? 0) > 0).length;
  // Logged out: a free test, if the chapter has one, is the one to try.
  const next = mine?.loggedIn ? nextOf(sorted, card) : sorted.find((t) => t.is_free) ?? sorted[0];
  const questions = sorted.reduce((n, t) => n + t.question_count, 0);
  const label = (t: PublicTest) => shortTitle(t.title, names);
  const parts = groupBy(sorted, (t) => partOf(t.title));
  return (
    <section className="chapter-card card">
      <div className="chapter-card-head">
        <div>
          <h3>{title}</h3>
          <p className="muted small">
            {sorted.length} test{sorted.length === 1 ? "" : "s"} · {questions} questions
            {done > 0 && <> · you finished <b>{done}</b></>}
          </p>
        </div>
        {next && <TestActions t={next} startLabel={done > 0 ? "Start next test" : undefined} />}
      </div>
      {done > 0 && (
        <span className="progress-bar" aria-hidden><span style={{ width: `${Math.round((100 * done) / sorted.length)}%` }} /></span>
      )}
      <p className="chapter-next small">
        {next ? <>{done > 0 ? "Next" : "First"}: <b>{label(next)}</b> · {next.question_count} Q · {next.duration_minutes} min</>
          : <>You have finished every test in this chapter. Open the list to take one again.</>}
      </p>
      {sorted.length > 1 && (
        <button type="button" className="link-button" aria-expanded={open} onClick={() => setOpen(!open)}>
          {open ? "Hide the tests" : `See all ${sorted.length} tests`}
        </button>
      )}
      {open && parts.map(([part, rows]) => (
        <div key={part} className="chapter-part">
          {parts.length > 1 && <h4 className="chapter-head">{part} <span className="muted small">· {rows.length}</span></h4>}
          <ul className="paper-list inner">
            {numbered(rows.map((t) => [t, label(t)] as const)).map(([t, l]) => <TestRow key={t.slug} t={t} label={l} />)}
          </ul>
        </div>
      ))}
    </section>
  );
}

"use client";

import Link from "next/link";
import type { PublicTest } from "@/lib/api";
import { FREE_LABEL, freeHref, useFreeOffer } from "@/lib/freeoffer";
import { useMine } from "@/lib/mine";
import type { TestCard } from "@/lib/tests";
import { paperLabel } from "@/lib/testnames";
import Icon from "@/components/Icon";

const num = (v: string | number) => Number(v).toString();

type Status = "progress" | "done" | "open" | "free" | "locked";

/** Where the visitor stands with a test: from their own list when logged in, else from the public data. */
function statusOf(t: PublicTest, c: TestCard | undefined, loggedIn: boolean): Status {
  if (c?.in_progress_attempt) return "progress";
  if (c && c.attempts > 0) return "done";
  if (t.is_free) return "free";
  if (loggedIn && c && !c.locked) return "open";
  return "locked";
}

const LABEL: Record<Status, string> = { progress: "In progress", done: "✓ Taken", open: "Unlocked", free: "Free", locked: "Locked" };

/** The small label on every public test: Free, Locked, Unlocked, In progress or Taken. */
export function StatusLabel({ t }: { t: PublicTest }) {
  const mine = useMine();
  const offer = useFreeOffer();
  const c = mine?.cards.get(t.slug);
  const known = statusOf(t, c, Boolean(mine?.loggedIn));
  const s = offer && known === "locked" ? "free" : known; // free for the first students: nothing is locked
  if (!mine && s === "locked") return null; // not known yet: say nothing rather than the wrong thing
  return (
    <span className={`chip ${s === "open" ? "done" : s}`}>
      {s === "locked" && <><Icon name="lock" size={13} /> </>}{LABEL[s]}{s === "done" && c && c.attempts > 1 ? ` ×${c.attempts}` : ""}
    </span>
  );
}

/** The buttons for a test. Logged in, they follow the student's own access: Resume, Start, Take again or Unlock. */
export function TestActions({ t, startLabel = "Start test" }: { t: PublicTest; startLabel?: string }) {
  const mine = useMine();
  const c = mine?.cards.get(t.slug);
  const s = statusOf(t, c, Boolean(mine?.loggedIn));
  const offer = useFreeOffer();
  const pack = t.unlock_with[0];
  const test = `/student/tests/${t.slug}`;

  if (s === "progress") {
    return <div className="test-actions"><Link className="button small" href={`/student/test/${c!.in_progress_attempt}`}>Resume test</Link></div>;
  }
  if (s === "done" || s === "open") {
    return (
      <div className="test-actions">
        <Link className="button small" href={test}>{s === "done" ? "Take again" : startLabel}</Link>
        {s === "done" && c?.last_attempt && <Link className="button small secondary" href={`/student/results/${c.last_attempt}`}>Result</Link>}
      </div>
    );
  }
  return (
    <div className="test-actions">
      {t.demo && (
        <Link className="button small" href={`/student/tests/${t.demo.slug}`} title={`${t.demo.question_count} questions, ${t.demo.duration_minutes} min`}>
          Free demo · {t.demo.question_count} Q
        </Link>
      )}
      {t.is_free ? (
        <Link className="button small secondary" href={test}>{startLabel}</Link>
      ) : pack && offer ? (
        <Link className="button small secondary" href={freeHref(mine?.loggedIn, pack.slug, test)}>{mine?.loggedIn ? "Open free" : FREE_LABEL}</Link>
      ) : pack ? (
        <Link className="button small secondary" href={`/series/${pack.slug}`}><Icon name="lock" size={14} /> Unlock</Link>
      ) : (
        <Link className="button small secondary" href={test}>View test</Link>
      )}
    </div>
  );
}

const facts = (t: PublicTest) => `${t.question_count} Q · ${num(t.total_marks)} marks · ${t.duration_minutes} min`;

/** A previous-year paper: year, which paper, facts, status and buttons, in one row. */
export function PaperRow({ t }: { t: PublicTest }) {
  return (
    <li>
      <div className="paper-row">
        <span className="paper-year">{t.pyq_year}</span>
        <span className="paper-info">
          <b>{paperLabel(t)} <StatusLabel t={t} /></b>
          <span className="muted small">{facts(t)}</span>
        </span>
        <TestActions t={t} />
      </div>
    </li>
  );
}

/** Any other test as one compact row: short name, facts, status and buttons. */
export function TestRow({ t, label }: { t: PublicTest; label: string }) {
  return (
    <li>
      <div className="paper-row">
        <span className="paper-info">
          <b><Link className="plain" href={`/student/tests/${t.slug}`}>{label}</Link> <StatusLabel t={t} />
            {t.hindi && <span className="chip hindi" title="Also in Hindi: switch the language on the test screen">हिन्दी</span>}</b>
          <span className="muted small">{facts(t)}</span>
        </span>
        <TestActions t={t} />
      </div>
    </li>
  );
}

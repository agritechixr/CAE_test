"use client";

import Link from "next/link";
import { rupees } from "@/lib/series";
import { KIND_LABEL, num, type TestCard } from "@/lib/tests";

/** A test in the student's list: start, resume, see the last result, or unlock it with a series. */
export default function TestCardView({ t }: { t: TestCard }) {
  return (
    <div className="card test-card">
      <div className="row-between">
        <span className="badge">{KIND_LABEL[t.kind]}</span>
        {t.is_free ? <span className="badge free">Free</span> : t.locked && <span className="badge">🔒 Locked</span>}
      </div>
      <h3>{t.title}</h3>
      <div className="muted small">
        {t.exam_name} · {t.question_count} questions · {num(t.total_marks)} marks · {t.duration_minutes} min
      </div>
      {t.attempts > 0 && (
        <div className="small">
          Taken {t.attempts} time{t.attempts > 1 ? "s" : ""}
          {t.best_score != null && <> · best {num(t.best_score)} / {num(t.total_marks)}</>}
          {t.last_attempt && <> · <Link href={`/student/results/${t.last_attempt}`}>Last result</Link></>}
        </div>
      )}
      <p>
        {t.locked && !t.in_progress_attempt && t.demo && (
          <><Link className="button" href={`/student/tests/${t.demo.slug}`}>Free demo ({t.demo.question_count} Q)</Link>{" "}</>
        )}
        {t.locked && !t.in_progress_attempt ? (
          t.unlock_with.length > 0 ? (
            <Link className="button secondary" href={`/series/${t.unlock_with[0].slug}`}>
              Unlock with {t.unlock_with[0].title} ({t.unlock_with[0].is_free ? "free" : rupees(t.unlock_with[0].price_paise)})
            </Link>
          ) : <span className="muted small">Not available yet</span>
        ) : t.in_progress_attempt ? (
          <Link className="button" href={`/student/test/${t.in_progress_attempt}`}>Resume test</Link>
        ) : (
          <Link className="button secondary" href={`/student/tests/${t.slug}`}>{t.attempts ? "Take again" : "Start"}</Link>
        )}
      </p>
    </div>
  );
}

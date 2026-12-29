"use client";

import Link from "next/link";
import { useFreeOffer } from "@/lib/freeoffer";
import { rupees } from "@/lib/series";
import { KIND_LABEL, num, type TestCard } from "@/lib/tests";
import Icon from "@/components/Icon";

/** A test in the student's list: start, resume, see the last result, or unlock it with a series.
 *  `hideKind` drops the type label where the list is already split by type; `showExam` adds the exam name. */
export default function TestCardView({ t, hideKind = false, showExam = true }: { t: TestCard; hideKind?: boolean; showExam?: boolean }) {
  const offer = useFreeOffer(); // free for the first students: a logged-in student opens the pack free
  const status = t.in_progress_attempt ? <span className="chip progress">In progress</span>
    : t.attempts > 0 ? <span className="chip done">✓ Taken{t.attempts > 1 ? ` ×${t.attempts}` : ""}</span>
    : t.is_free || (t.locked && offer) ? <span className="chip free">Free</span>
    : t.locked ? <span className="chip locked"><Icon name="lock" size={13} /> Locked</span> : null;

  return (
    <article className="tcard">
      {(!hideKind || showExam || status) && (
        <div className="tcard-top">
          {!hideKind ? <span className="tcard-kind">{KIND_LABEL[t.kind]}</span> : showExam ? <span className="tcard-kind">{t.exam_name}</span> : <span />}
          {status}
        </div>
      )}
      <h3 className="tcard-title">{t.title}</h3>
      <ul className="tcard-meta" aria-label="Test details">
        <li><b>{t.question_count}</b> questions</li>
        <li><b>{num(t.total_marks)}</b> marks</li>
        <li><b>{t.duration_minutes}</b> min</li>
        {!hideKind && showExam && <li>{t.exam_name}</li>}
      </ul>
      {t.attempts > 0 && (
        <div className="tcard-score small">
          {t.best_score != null && <>Best <b>{num(t.best_score)}</b> / {num(t.total_marks)}</>}
          {t.last_attempt && <> · <Link href={`/student/results/${t.last_attempt}`}>Last result</Link></>}
        </div>
      )}
      <div className="tcard-actions">
        {t.locked && !t.in_progress_attempt ? (
          <>
            {t.demo && <Link className="button small" href={`/student/tests/${t.demo.slug}`}>Free demo ({t.demo.question_count} Q)</Link>}
            {t.unlock_with.length > 0 ? (
              <Link className="button small secondary" href={`/series/${t.unlock_with[0].slug}`}>
                {offer ? "Open free" : `Unlock · ${t.unlock_with[0].is_free ? "free" : rupees(t.unlock_with[0].price_paise)}`}
              </Link>
            ) : <span className="muted small">Not available yet</span>}
          </>
        ) : t.in_progress_attempt ? (
          <Link className="button small" href={`/student/test/${t.in_progress_attempt}`}>Resume test</Link>
        ) : (
          <Link className={`button small${t.attempts ? " secondary" : ""}`} href={`/student/tests/${t.slug}`}>
            {t.attempts ? "Take again" : "Start test"}
          </Link>
        )}
      </div>
    </article>
  );
}

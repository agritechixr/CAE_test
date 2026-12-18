import Link from "next/link";
import type { PublicTest } from "@/lib/api";
import { rupees } from "@/lib/series";

const num = (v: string) => Number(v).toString();

export function paperLabel(t: PublicTest) {
  const part = t.title.match(/Paper\s+([IVX]+|\d+)\b/);
  if (part) return `Paper ${part[1]}`;
  const shift = t.title.match(/\(shift\s+(\d+)\)/i);
  return shift ? `Shift ${shift[1]}` : "Full paper";
}

/** "Free demo" and "full test" buttons for a test: the full test is free, or unlocked by its pack. */
export function TestActions({ t }: { t: PublicTest }) {
  const pack = t.unlock_with[0];
  return (
    <div className="test-actions">
      {t.demo && (
        <Link className="button small" href={`/student/tests/${t.demo.slug}`} title={`${t.demo.question_count} questions, ${t.demo.duration_minutes} min`}>
          🎁 Free demo · {t.demo.question_count} Q
        </Link>
      )}
      {t.is_free ? (
        <Link className="button small secondary" href={`/student/tests/${t.slug}`}>Start test</Link>
      ) : pack ? (
        <Link className="button small secondary" href={`/series/${pack.slug}`}>🔒 Full test · {rupees(pack.price_paise)}</Link>
      ) : (
        <Link className="button small secondary" href={`/student/tests/${t.slug}`}>View test</Link>
      )}
    </div>
  );
}

export function PaperRow({ t }: { t: PublicTest }) {
  return (
    <li>
      <div className="paper-row">
        <span className="paper-year">{t.pyq_year}</span>
        <span className="paper-info">
          <b>{paperLabel(t)}</b>
          <span className="muted small">{t.question_count} Q · {num(t.total_marks)} marks · {t.duration_minutes} min</span>
        </span>
        <TestActions t={t} />
      </div>
    </li>
  );
}

export function TestTile({ t, label }: { t: PublicTest; label?: string }) {
  return (
    <div className="card test-tile lift">
      <div className="row-between">
        <h3><Link href={`/student/tests/${t.slug}`}>{label ?? t.title}</Link></h3>
        {t.is_free ? <span className="badge free">Free</span> : t.demo && <span className="badge free">Free demo</span>}
      </div>
      <div className="tile-facts">
        <span>❓ {t.question_count} Q</span>
        <span>🏆 {num(t.total_marks)} marks</span>
        <span>⏱ {t.duration_minutes} min</span>
      </div>
      <TestActions t={t} />
    </div>
  );
}

/** Natural order: "mock test 2" before "mock test 10". */
export const natural = (a: PublicTest, b: PublicTest) => a.title.localeCompare(b.title, undefined, { numeric: true });

/** Group by a key, keeping first-seen order. */
export function groupBy<T>(list: T[], key: (x: T) => string): [string, T[]][] {
  const out = new Map<string, T[]>();
  for (const x of list) out.set(key(x), [...(out.get(key(x)) ?? []), x]);
  return [...out.entries()];
}

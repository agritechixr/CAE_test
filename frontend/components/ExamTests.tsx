import Icon from "@/components/Icon";
import PackBox from "@/components/PackBox";
import { PaperRow, StatusLabel, TestRow } from "@/components/PublicTests";
import type { PublicTest } from "@/lib/api";
import { byArea, chapterOf } from "@/lib/testgroups";
import { groupBy, natural, shortTitle } from "@/lib/testnames";

/** Labels that repeat ("Tractors and Power Tillers" four times) get "· test 1", "· test 2", ... */
export function numbered<T>(rows: (readonly [T, string])[]): (readonly [T, string])[] {
  const total = new Map<string, number>();
  for (const [, l] of rows) total.set(l, (total.get(l) ?? 0) + 1);
  const seen = new Map<string, number>();
  return rows.map(([t, l]) => {
    if ((total.get(l) ?? 0) < 2) return [t, l] as const;
    const n = (seen.get(l) ?? 0) + 1;
    seen.set(l, n);
    return [t, `${l} · test ${n}`] as const;
  });
}

const plural = (n: number, one: string, many = `${one}s`) => `${n} ${n === 1 ? one : many}`;

/** One exam's tests in three parts: previous-year papers, full-length mocks, and chapter-wise tests by area. */
export default function ExamTests({ tests, names, openFirst = true }: { tests: PublicTest[]; names: string[]; openFirst?: boolean }) {
  const pyq = tests.filter((t) => t.kind === "previous_year")
    .sort((a, b) => (b.pyq_year ?? 0) - (a.pyq_year ?? 0) || natural(a, b));
  const full = tests.filter((t) => t.kind === "full_length").sort(natural);
  const chapter = tests.filter((t) => t.kind === "topic_wise" || t.kind === "subject_wise");
  const areas = byArea(chapter);
  const core = areas.filter((a) => !a.area.gs);
  const gs = areas.filter((a) => a.area.gs);

  const Areas = ({ list }: { list: typeof areas }) => (
    <div className="accordion area-list">
      {list.map(({ area, tests: ts }) => (
        <details key={area.key}>
          <summary>
            <span>{area.label}{ts.some((t) => t.is_free) && <span className="chip free">Free</span>}</span>
            <span className="muted small">{plural(ts.length, "test")}</span>
          </summary>
          <div className="area-body">
            {groupBy(ts, chapterOf).map(([chapter, rows]) => (
              <div key={chapter} className="chapter-block">
                <h4 className="chapter-head">{shortTitle(chapter, names)} <span className="muted small">· {rows.length}</span></h4>
                <ul className="paper-list inner">
                  {numbered(rows.sort(natural).map((t) => (
                    // The topic names a test unless it only repeats the chapter: then the test's own title does.
                    [t, shortTitle(t.topic && t.topic !== chapter ? t.topic : t.title, names)] as const
                  ))).map(([t, label]) => <TestRow key={t.slug} t={t} label={label} />)}
                </ul>
              </div>
            ))}
          </div>
        </details>
      ))}
    </div>
  );

  // The pack that unlocks this exam's tests: its price is shown once, in a box above the tests.
  const pack = tests.flatMap((t) => t.unlock_with).find((p) => !p.is_free);

  return (
    <div className="exam-tests">
      {pack && <PackBox slug={pack.slug} counts={testCounts(tests)} />}
      {pyq.length > 0 && (
        <details className="sub-drop kind-pyq" open={openFirst}>
          <summary><Icon name="scroll" size={18} /> Previous-year papers (PYQ) <span className="muted small">{pyq.length}</span>
            {pyq.find((t) => t.is_free) && <StatusLabel t={pyq.find((t) => t.is_free)!} />}</summary>
          <ul className="paper-list">{pyq.map((t) => <PaperRow key={t.slug} t={t} />)}</ul>
        </details>
      )}
      {full.length > 0 && (
        <details className="sub-drop kind-full" open={openFirst && pyq.length === 0}>
          <summary><Icon name="file" size={18} /> Full-length mock tests <span className="muted small">{full.length}</span></summary>
          <ul className="paper-list">{full.map((t) => <TestRow key={t.slug} t={t} label={shortTitle(t.title, names)} />)}</ul>
        </details>
      )}
      {chapter.length > 0 && (
        <details className="sub-drop kind-chapter" open={openFirst && pyq.length === 0 && full.length === 0}>
          <summary><Icon name="target" size={18} /> Chapter-wise tests <span className="muted small">{chapter.length}</span></summary>
          {core.length > 0 && (
            <>
              {gs.length > 0 && <h3 className="area-side">Agricultural Engineering</h3>}
              <Areas list={core} />
            </>
          )}
          {gs.length > 0 && (
            <>
              <h3 className="area-side">General Studies, Hindi and English</h3>
              <Areas list={gs} />
            </>
          )}
        </details>
      )}
    </div>
  );
}

/** "3 PYQ · 11 full mocks · 173 chapter tests" for an exam's summary line. */
export function testCounts(tests: PublicTest[]): string {
  const pyq = tests.filter((t) => t.kind === "previous_year").length;
  const full = tests.filter((t) => t.kind === "full_length").length;
  const chapter = tests.filter((t) => t.kind === "topic_wise" || t.kind === "subject_wise").length;
  return [pyq && `${pyq} PYQ`, full && plural(full, "full mock"), chapter && plural(chapter, "chapter test")].filter(Boolean).join(" · ");
}

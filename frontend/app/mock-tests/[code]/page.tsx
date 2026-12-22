import type { Metadata } from "next";
import ExamHead from "@/components/ExamHead";
import Link from "next/link";
import { initials, type TileItem, Tiles } from "@/components/ExamNav";
import { kindTiles, loadExamTests, splitTests } from "@/components/ExamTestPages";
import { testCounts } from "@/components/ExamTests";
import PackBox from "@/components/PackBox";
import { loadExam } from "@/lib/examinfo";
import { ownTests } from "@/lib/groups";
import { examYear, SITE_URL } from "@/lib/site";

export const dynamic = "force-dynamic";

export async function generateMetadata({ params }: { params: Promise<{ code: string }> }): Promise<Metadata> {
  const data = await loadExam((await params).code);
  if (!data) return { title: "Mock tests" };
  const { exam: e, tests } = data;
  const n = (kinds: string[]) => tests.filter((t) => kinds.includes(t.kind)).length;
  const full = n(["full_length"]), chapter = n(["topic_wise", "subject_wise"]), pyq = n(["previous_year"]);
  const parts = [full && `${full} full-length mocks`, chapter && `${chapter} chapter-wise tests`, pyq && `${pyq} previous-year papers`]
    .filter(Boolean).join(", ");
  return { title: `${e.short_name} mock tests ${examYear()}: online test series with solutions`,
           description: `${e.name}: ${parts || "online tests"} in the real exam pattern and time, with solutions, rank and `
             + "percentile, and your weak chapters after each test. Start with a free test.",
           alternates: { canonical: `${SITE_URL}/mock-tests/${e.code}` } };
}

/** One exam's tests: the pack box, then a tile for each kind (PYQ, full mocks, chapter tests), each on its own page.
 *  An exam with a separate paper per functional group (ICAR T-3/T-4) first asks which group, as tiles. */
export default async function ExamMockTestsPage({ params, searchParams }: {
  params: Promise<{ code: string }>; searchParams: Promise<{ g?: string }>;
}) {
  const { code } = await params;
  const data = await loadExamTests(code, (await searchParams).g);
  const { exam, tests, groups, group, q } = data;

  if (groups.length > 0 && !group) {
    const tile = (g: (typeof groups)[number]): TileItem => {
      const own = ownTests(tests, g).length; // no group chosen: `tests` is every test
      return { href: `/mock-tests/${exam.code}?g=${g.key}`, title: g.name, note: g.kind || undefined, mark: initials(g.name),
               meta: own ? `${own} tests + common Prelims tests` : "Prelims tests now · Mains tests coming soon",
               badge: own ? undefined : "Prelims only" };
    };
    return (
      <>
        <ExamHead exam={exam} section="mock-tests" backLabel="All exams" />
        <div className="tiles-head"><h2>Choose your functional group</h2></div>
        <p className="muted">You apply for one group. Prelims (Paper I) is the same for every group; Mains (Paper II) is set
          for your group, so pick it to see the tests that matter to you.</p>
        <Tiles items={groups.map(tile)} />
      </>
    );
  }

  // The pack that unlocks this exam's (or this group's own) tests: its price is shown once, above the tiles.
  const own = group ? ownTests(tests, group) : tests;
  const pack = own.flatMap((t) => t.unlock_with).find((p) => !p.is_free);
  const split = splitTests(tests);
  return (
    <>
      <ExamHead exam={exam} section="mock-tests" backLabel="All exams" />
      {group && (
        <div className="sub-head tone-0">
          <span className="tile-mark" aria-hidden>{initials(group.name)}</span>
          <div>
            <h2>{group.name}</h2>
            <span className="muted small">{group.kind}{group.kind && " · "}<Link href={`/mock-tests/${exam.code}`}>Change group</Link></span>
          </div>
        </div>
      )}
      {group && own.length === 0 && (
        <p className="notice">Mains (Paper II) tests for {group.name} are being prepared. The common Prelims tests below are open now.</p>
      )}
      {tests.length === 0 ? <p className="muted">Tests for {exam.short_name} are being prepared.</p> : (
        <>
          {pack && <PackBox slug={pack.slug} counts={testCounts(own)} />}
          <Tiles big items={kindTiles(exam.code, split, q)} />
        </>
      )}
    </>
  );
}

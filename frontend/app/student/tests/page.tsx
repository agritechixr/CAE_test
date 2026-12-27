"use client";

import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useMemo, useState } from "react";
import { ApiError } from "@/lib/auth";
import TestCardView from "@/components/TestCard";
import { TEST_TYPES, tabOf, tests, type TestCard, type TestKind } from "@/lib/tests";
import { inOrder, nextOf } from "@/lib/chapters";
import { areaOf, chapterOf, CORE_AREAS, GS_AREAS } from "@/lib/testgroups";
import { groupBy } from "@/lib/testnames";
import { useRequireUser } from "@/lib/useUser";
import Icon from "@/components/Icon";
import Skeleton from "@/components/Skeleton";


type Status = "all" | "new" | "progress" | "taken" | "free";
const STATUS_LABEL: Record<Status, string> = {
  all: "All tests", new: "Not attempted yet", progress: "In progress", taken: "Already taken", free: "Free tests",
};

const byTitle = (a: TestCard, b: TestCard) => a.title.localeCompare(b.title, "en", { numeric: true });

const AREA_ORDER = [...CORE_AREAS, ...GS_AREAS].map((a) => a.key);

export default function TestsPage() {
  return (
    <Suspense fallback={<p className="muted">Loading…</p>}>
      <TestsPageInner />
    </Suspense>
  );
}

/** One chapter: how many tests, how many are done, and the next one. All its tests open below (at once when the
 *  student is searching or filtering). */
function Chapter({ title, tests: list, all }: { title: string; tests: TestCard[]; all: boolean }) {
  const [open, setOpen] = useState(false);
  const sorted = [...list].sort(inOrder);
  const done = sorted.filter((t) => t.attempts > 0).length;
  const next = nextOf(sorted, (t) => t);
  const href = next && (next.in_progress_attempt ? `/student/test/${next.in_progress_attempt}` : `/student/tests/${next.slug}`);
  return (
    <div className="chapter-line">
      <div className="chapter-card-head">
        <div>
          <b>{title}</b>
          <p className="muted small">{sorted.length} test{sorted.length === 1 ? "" : "s"}{done > 0 && ` · ${done} taken`}</p>
        </div>
        <div className="test-actions">
          {href && <Link className="button small" href={href}>
            {next.in_progress_attempt ? "Resume test" : next.locked ? "View test" : done > 0 ? "Start next test" : "Start test"}</Link>}
          {!all && <button type="button" className="button small secondary" aria-expanded={open} onClick={() => setOpen(!open)}>
            {open ? "Hide tests" : "All tests"}</button>}
        </div>
      </div>
      {(open || all) && <div className="tgrid">{sorted.map((t) => <TestCardView key={t.slug} t={t} hideKind showExam={false} />)}</div>}
    </div>
  );
}

function TestsPageInner() {
  const { user } = useRequireUser();
  const router = useRouter();
  const pathname = usePathname();
  const params = useSearchParams();
  const [items, setItems] = useState<TestCard[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  const exam = params.get("exam")?.toUpperCase() ?? "";
  const status = (params.get("status") as Status) || "all";
  const q = params.get("q") ?? "";
  const [search, setSearch] = useState(q);

  /** Change one filter and keep the others, in the address bar (so the page can be bookmarked or shared). */
  const setParam = (key: string, value: string) => {
    const next = new URLSearchParams(params.toString());
    if (value) next.set(key, value);
    else next.delete(key);
    router.replace(`${pathname}?${next.toString()}`, { scroll: false });
  };

  useEffect(() => {
    if (!user) return;
    tests.list().then(setItems).catch((err) => setError(err instanceof ApiError ? err.message : "Could not load tests."));
  }, [user]);

  // Typing in the search box updates the address bar after a short pause.
  useEffect(() => {
    const id = setTimeout(() => { if (search !== q) setParam("q", search.trim()); }, 300);
    return () => clearTimeout(id);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [search]);

  const exams = useMemo(() => {
    const seen = new Map<string, string>();
    for (const t of items ?? []) seen.set(t.exam_code, t.exam_name);
    return [...seen].map(([code, name]) => ({ code, name })).sort((a, b) => a.name.localeCompare(b.name));
  }, [items]);

  // Everything except the type: the tab counts follow the other filters.
  const filtered = useMemo(() => {
    const words = q.toLowerCase().split(/\s+/).filter(Boolean);
    return (items ?? []).filter((t) =>
      (!exam || t.exam_code === exam)
      && (status === "all" || (status === "new" && t.attempts === 0 && !t.in_progress_attempt)
        || (status === "progress" && !!t.in_progress_attempt) || (status === "taken" && t.attempts > 0)
        || (status === "free" && t.is_free))
      && words.every((w) => `${t.title} ${t.exam_name}`.toLowerCase().includes(w)));
  }, [items, exam, status, q]);

  const counts = useMemo(() => {
    const c = {} as Record<TestKind, number>;
    for (const { kind } of TEST_TYPES) c[kind] = filtered.filter((t) => tabOf(t.kind) === kind).length;
    return c;
  }, [filtered]);

  const available = TEST_TYPES.filter(({ kind }) => (items ?? []).some((t) => tabOf(t.kind) === kind));
  const typeParam = params.get("type") as TestKind | null;
  const asked = typeParam ? tabOf(typeParam) : null;
  const kind: TestKind | undefined = available.find((x) => x.kind === asked)?.kind
    ?? available.find((x) => counts[x.kind] > 0)?.kind ?? available[0]?.kind;
  const shown = filtered.filter((t) => tabOf(t.kind) === kind);
  const manyExams = new Set(shown.map((t) => t.exam_code)).size > 1;

  // Groups: by exam for papers and mocks. Chapter-wise tests by area (farm machinery, irrigation, ...,
  // then General Studies), and inside an area by chapter.
  const groups = useMemo(() => {
    const chapterTab = kind === "topic_wise";
    const map = new Map<string, { exam: string; area: number; tests: TestCard[] }>();
    for (const t of shown) {
      const area = chapterTab ? areaOf(t) : null;
      const label = t.paper ?? area?.label; // another subject's tests (ICAR PG Horticulture, …) stand under its name
      const name = area ? (manyExams ? `${t.exam_name} · ${label}` : label!) : t.exam_name;
      const g = map.get(name) ?? { exam: t.exam_name, area: area ? (t.paper ? AREA_ORDER.length : AREA_ORDER.indexOf(area.key)) : 0, tests: [] };
      g.tests.push(t);
      map.set(name, g);
    }
    const list = [...map].map(([name, g]) => ({
      name, exam: g.exam, area: g.area,
      tests: kind === "previous_year" ? g.tests.sort((a, b) => (b.pyq_year ?? 0) - (a.pyq_year ?? 0) || byTitle(a, b))
        : chapterTab ? g.tests.sort((a, b) => chapterOf(a).localeCompare(chapterOf(b)) || byTitle(a, b)) : g.tests.sort(byTitle),
    }));
    return list.sort((a, b) => a.exam.localeCompare(b.exam) || a.area - b.area || a.name.localeCompare(b.name, "en", { numeric: true }));
  }, [shown, kind, manyExams]);

  if (!user) return <Skeleton count={6} kind="row" />;
  const running = (items ?? []).filter((t) => t.in_progress_attempt);
  const collapsible = kind === "topic_wise";

  return (
    <>
      <p className="muted breadcrumb"><Link href="/student">Dashboard</Link> › Mock tests</p>
      <div className="page-head">
        <h1>Mock tests</h1>
        <Link href="/student/performance" className="muted">My results and progress →</Link>
      </div>

      {running.length > 0 && (
        <div className="resume-bar">
          <b>Continue where you left off:</b>
          {running.map((t) => <Link key={t.slug} className="button small" href={`/student/test/${t.in_progress_attempt}`}>{t.title}</Link>)}
        </div>
      )}

      {error && <p className="error">{error}</p>}
      {!items ? <Skeleton count={6} kind="row" /> : items.length === 0 ? (
        <div className="card">
          <p>No tests are open for your examinations yet.</p>
          <Link href="/student/exams">Choose your examinations</Link>
        </div>
      ) : (
        <>
          <nav className="type-tabs" aria-label="Type of test">
            {available.map((x) => (
              <button key={x.kind} type="button" className={x.kind === kind ? "active" : undefined}
                aria-pressed={x.kind === kind} onClick={() => setParam("type", x.kind)}>
                <Icon name={x.icon} size={18} /> {x.label} <span className="count">{counts[x.kind]}</span>
              </button>
            ))}
          </nav>

          <div className="test-filters">
            <label>
              <span>Type</span>
              <select value={kind} onChange={(e) => setParam("type", e.target.value)}>
                {available.map((x) => <option key={x.kind} value={x.kind}>{x.label} ({counts[x.kind]})</option>)}
              </select>
            </label>
            {exams.length > 1 && (
              <label>
                <span>Exam</span>
                <select value={exam} onChange={(e) => setParam("exam", e.target.value)}>
                  <option value="">All exams</option>
                  {exams.map((e) => <option key={e.code} value={e.code}>{e.name}</option>)}
                </select>
              </label>
            )}
            <label>
              <span>Show</span>
              <select value={status} onChange={(e) => setParam("status", e.target.value === "all" ? "" : e.target.value)}>
                {(Object.keys(STATUS_LABEL) as Status[]).map((s) => <option key={s} value={s}>{STATUS_LABEL[s]}</option>)}
              </select>
            </label>
            <label className="grow">
              <span>Search</span>
              <input type="search" placeholder="Test name, e.g. mock test 3" value={search} onChange={(e) => setSearch(e.target.value)} />
            </label>
          </div>

          <p className="muted small type-blurb">
            {TEST_TYPES.find((x) => x.kind === kind)?.blurb} · {shown.length} test{shown.length === 1 ? "" : "s"}
            {(exam || status !== "all" || q) && <> · <button type="button" className="link-button" onClick={() => {
              setSearch(""); router.replace(`${pathname}${kind ? `?type=${kind}` : ""}`, { scroll: false });
            }}>Clear filters</button></>}
          </p>

          {shown.length === 0 ? (
            <div className="card empty"><p>No {TEST_TYPES.find((x) => x.kind === kind)?.label.toLowerCase()} match these filters.</p></div>
          ) : collapsible ? (
            groups.map((g, i) => {
              const taken = g.tests.filter((t) => t.attempts > 0).length;
              return (
                <details key={g.name} className="test-group" open={i === 0 || !!q || groups.length <= 3}>
                  <summary>
                    <span className="test-group-name">{g.name}</span>
                    <span className="muted small">{g.tests.length} test{g.tests.length === 1 ? "" : "s"}{taken > 0 && ` · ${taken} taken`}</span>
                  </summary>
                  {groupBy(g.tests, chapterOf).map(([chapter, rows]) => (
                    <Chapter key={chapter} title={chapter} tests={rows} all={status !== "all" || !!q} />
                  ))}
                </details>
              );
            })
          ) : (
            groups.map((g) => (
              <section key={g.name} className="test-section">
                {groups.length > 1 && <h2>{g.name} <span className="muted small">· {g.tests.length}</span></h2>}
                <div className="tgrid">{g.tests.map((t) => <TestCardView key={t.slug} t={t} hideKind showExam={manyExams && groups.length <= 1} />)}</div>
              </section>
            ))
          )}
        </>
      )}
    </>
  );
}

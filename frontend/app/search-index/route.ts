import { NextResponse } from "next/server";
import { api, type PublicTest } from "@/lib/api";
import { loadExams } from "@/lib/examinfo";
import { EXAM_WORDS, type SearchItem } from "@/lib/search";
import { areasOf, chapterIn, paperPath, papersOf, testsOf } from "@/lib/paperflow";
import { byArea } from "@/lib/testgroups";
import { natural } from "@/lib/testnames";

// The same split as the pages use (components/ExamTestPages splitTests).
function splitTests(tests: PublicTest[]) {
  const pyq = tests.filter((t) => t.kind === "previous_year").sort((a, b) => (b.pyq_year ?? 0) - (a.pyq_year ?? 0) || natural(a, b));
  const full = tests.filter((t) => t.kind === "full_length").sort(natural);
  const chapter = tests.filter((t) => t.kind === "topic_wise" || t.kind === "subject_wise");
  return { pyq, full, chapter, areas: byArea(chapter) };
}

// Rebuilt at most every 10 minutes: new tests and packs show up without a deploy.
export const revalidate = 600;

/** The exam-specific half of the site search: each exam's sections, syllabus subjects, chapter areas, papers, packs. */
export async function GET() {
  const [data, packs] = await Promise.all([loadExams(true), api.packs().catch(() => [])]);
  if (!data) return NextResponse.json([], { headers: { "Cache-Control": "public, max-age=60" } });
  const out: SearchItem[] = [];
  for (const e of data.exams) {
    const short = e.short_name;
    const kw = EXAM_WORDS[e.code] ?? "";
    const add = (item: Omit<SearchItem, "g" | "k"> & { k?: string }) =>
      out.push({ ...item, g: short, k: `${kw} ${short} ${item.k ?? ""}` });
    const split = splitTests(data.tests.filter((t) => t.exam_code === e.code));
    const flow = { exam: e, tests: data.tests.filter((t) => t.exam_code === e.code), ...papersOf(e) };
    const one = flow.papers.length === 1;
    const home = `/mock-tests/${e.code}`;

    add({ t: `${short} mock tests`, s: e.name, h: home, k: "mock tests all papers", p: 6 });
    add({ t: `${short} syllabus`, s: "Topic by topic, for each paper", h: one ? `${paperPath(e.code, flow.papers[0].key)}/syllabus` : `/syllabus/${e.code}`, k: "syllabus topics", p: 5 });
    add({ t: `${short} exam pattern`, s: "Questions, marks, time, negative marking", h: one ? `${paperPath(e.code, flow.papers[0].key)}/syllabus` : `/syllabus/${e.code}`, k: "pattern marking", p: 4 });
    add({ t: `${short} preparation guide`, h: `/guides/${e.code}`, k: "guide strategy tips books", p: 4 });
    add({ t: `${short} notifications`, s: "Official dates, forms, admit cards, results", h: `/notices?exam=${e.code}`, k: "notifications", p: 3 });
    const pack = packs.find((p) => p.exam_code === e.code && !p.is_free && p.price_paise > 0);
    if (pack) add({ t: `${short} complete pack`, s: `₹${Math.round((pack.offer_price_paise ?? pack.price_paise) / 100)} · every test for 1 year`, h: `/series/${pack.slug}`, k: "pack price buy fees series", p: 4 });

    for (const paper of flow.papers) {
      const base = paperPath(e.code, paper.key);
      const name = one ? short : `${short} ${paper.head ? `${paper.head.name} ${paper.name}` : paper.name}`;
      const tests = testsOf(paper, flow);
      const pyq = tests.filter((t) => t.kind === "previous_year").length;
      const full = tests.filter((t) => t.kind === "full_length").length;
      const areas = areasOf(paper, tests);
      const chapter = areas.reduce((n, a) => n + a.tests.length, 0);
      if (!one) add({ t: name, s: "Mock tests", h: `${base}/tests`, k: `paper ${paper.name} ${paper.kind ?? ""}`, p: 5 });
      add({ t: `${name} syllabus`, s: `${paper.subjects.reduce((n, x) => n + x.topics.length, 0)} topics, with the exam pattern`, h: `${base}/syllabus`,
            k: `syllabus topics ${paper.subjects.flatMap((x) => x.topics).join(" ")}`, p: 5 });
      if (pyq) add({ t: `${name} previous-year papers`, s: `${pyq} papers`, h: `${base}/tests/pyq`, k: "pyq previous papers", p: 5 });
      if (full) add({ t: `${name} full-length mock tests`, s: `${full} tests`, h: `${base}/tests/full`, k: "full mock", p: 5 });
      if (chapter) add({ t: `${name} chapter-wise tests`, s: `${chapter} tests`, h: `${base}/tests/chapter`, k: "chapter topic", p: 5 });
      for (const a of areas) {
        add({ t: a.name, s: `${name} chapter tests · ${a.tests.length}`, h: `${base}/tests/chapter/${a.key}`, k: `chapter ${a.name}`, p: 2 });
        const chapters = new Map<string, number>();
        for (const t of a.tests) chapters.set(chapterIn(a, t), (chapters.get(chapterIn(a, t)) ?? 0) + 1);
        for (const [c, n] of chapters)
          if (c.toLowerCase() !== a.name.toLowerCase())
            add({ t: c, s: `${name} · ${a.name} · ${n} test${n === 1 ? "" : "s"}`, h: `${base}/tests/chapter/${a.key}`, k: "chapter tests practice", p: 0 });
      }
    }
    for (const t of split.pyq)
      add({ t: t.title, s: `${short} previous-year paper`, h: `/student/tests/${t.slug}`, k: "pyq previous paper", p: 1 });
    for (const t of split.full)
      add({ t: t.title, s: `${short} full mock${t.is_free ? " · free" : ""}${t.hindi ? " · हिन्दी" : ""}`, h: `/student/tests/${t.slug}`, k: `full mock${t.hindi ? " hindi हिंदी हिन्दी" : ""}`, p: 0 });
  }
  return NextResponse.json(out, { headers: { "Cache-Control": "public, max-age=300" } });
}

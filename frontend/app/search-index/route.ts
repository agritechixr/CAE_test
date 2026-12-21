import { NextResponse } from "next/server";
import { api, type PublicTest } from "@/lib/api";
import { loadExams } from "@/lib/examinfo";
import { EXAM_WORDS, type SearchItem } from "@/lib/search";
import { byArea, chapterOf } from "@/lib/testgroups";
import { natural } from "@/lib/testnames";

// The same URL pieces as the pages use (components/ExamNav slugify, components/ExamTestPages splitTests).
const slugify = (s: string) =>
  s.toLowerCase().normalize("NFKD").replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 80) || "x";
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

    add({ t: `${short} mock tests`, s: e.name, h: `/mock-tests/${e.code}`, k: "mock tests all", p: 6 });
    if (split.pyq.length)
      add({ t: `${short} previous-year papers`, s: `${split.pyq.length} papers`, h: `/papers/${e.code}`, k: "pyq previous papers", p: 5 });
    if (split.full.length)
      add({ t: `${short} full-length mock tests`, s: `${split.full.length} tests`, h: `/mock-tests/${e.code}/full`, k: "full mock", p: 5 });
    if (split.chapter.length)
      add({ t: `${short} chapter-wise tests`, s: `${split.chapter.length} tests`, h: `/mock-tests/${e.code}/chapter`, k: "chapter topic", p: 5 });
    add({ t: `${short} syllabus`, h: `/syllabus/${e.code}`, k: "syllabus topics", p: 5 });
    add({ t: `${short} exam pattern`, s: "Questions, marks, time, negative marking", h: `/exams/${e.code}`, k: "pattern marking", p: 4 });
    add({ t: `${short} preparation guide`, h: `/guides/${e.code}`, k: "guide strategy tips books", p: 4 });
    add({ t: `${short} notifications`, s: "Official dates, forms, admit cards, results", h: `/notices?exam=${e.code}`, k: "notifications", p: 3 });
    const pack = packs.find((p) => p.exam_code === e.code && !p.is_free && p.price_paise > 0);
    if (pack) add({ t: `${short} complete pack`, s: `₹${Math.round((pack.offer_price_paise ?? pack.price_paise) / 100)} · every test for 1 year`, h: `/series/${pack.slug}`, k: "pack price buy fees series", p: 4 });

    for (const a of split.areas)
      add({ t: a.area.label.replace(/ \(.*\)$/, ""), s: `${short} chapter tests · ${a.tests.length}`, h: `/mock-tests/${e.code}/chapter/${a.area.key}`, k: `chapter ${a.area.label}`, p: 2 });
    for (const a of split.areas) {
      const chapters = new Map<string, number>();
      for (const t of a.tests) chapters.set(chapterOf(t), (chapters.get(chapterOf(t)) ?? 0) + 1);
      for (const [chapter, n] of chapters)
        if (chapter && chapter.toLowerCase() !== a.area.label.toLowerCase())
          add({ t: chapter, s: `${short} · ${a.area.label.replace(/ \(.*\)$/, "")} · ${n} test${n === 1 ? "" : "s"}`,
                h: `/mock-tests/${e.code}/chapter/${a.area.key}`, k: "chapter tests practice", p: 0 });
    }
    for (const s of e.subjects)
      add({ t: s.name, s: `${short} syllabus · ${s.topics.length} topics`, h: `/syllabus/${e.code}/${slugify(s.name)}`, k: `syllabus ${s.topics.join(" ")}`, p: 1 });
    for (const t of split.pyq)
      add({ t: t.title, s: `${short} previous-year paper`, h: `/student/tests/${t.slug}`, k: "pyq previous paper", p: 1 });
    for (const t of split.full)
      add({ t: t.title, s: `${short} full mock${t.is_free ? " · free" : ""}${t.hindi ? " · हिन्दी" : ""}`, h: `/student/tests/${t.slug}`, k: `full mock${t.hindi ? " hindi हिंदी हिन्दी" : ""}`, p: 0 });
  }
  return NextResponse.json(out, { headers: { "Cache-Control": "public, max-age=300" } });
}

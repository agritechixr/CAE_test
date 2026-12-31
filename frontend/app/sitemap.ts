import type { MetadataRoute } from "next";
import { pyq } from "@/lib/free";
import { api } from "@/lib/api";
import type { PublicTest } from "@/lib/api";
import { type ExamInfo, loadExams } from "@/lib/examinfo";
import { areasOf, kindGroups, kindPath, onlyPaper, paperPath, papersOf, testsOf } from "@/lib/paperflow";
import { issuePath, KINDS, loadIssues } from "@/lib/magazine";
import { noticePath } from "@/lib/notices";
import { SITE_URL } from "@/lib/site";

export const dynamic = "force-dynamic";

/** Every page of one exam's flow: each paper's syllabus, tests and broad topics. */
function flowPages(e: ExamInfo, tests: PublicTest[]): [string, number][] {
  const flow = { exam: e, tests, ...papersOf(e) };
  const out: [string, number][] = [];
  for (const kind of ["full", "pyq"] as const) {
    const groups = kindGroups(flow, kind);
    if (groups.length) out.push([kindPath(e.code, kind), 0.7]);
    if (groups.length > 1) for (const g of groups) out.push([kindPath(e.code, kind, g.key), 0.6]);
  }
  for (const p of flow.papers) {
    const base = paperPath(e.code, p.key);
    const own = testsOf(p, flow);
    out.push([`${base}/syllabus`, 0.7]);
    if (own.length && flow.papers.length > 1) out.push([`${base}/tests`, 0.7]);
    const areas = areasOf(p, own);
    if (areas.length) out.push([`${base}/tests/chapter`, 0.7]);
    for (const a of areas) out.push([`${base}/tests/chapter/${a.key}`, 0.6]);
  }
  return out;
}

/** Public pages for search engines: the main pages, each exam's pages and guide, each pack and each notice. */
export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const now = new Date();
  const page = (path: string, priority: number, changeFrequency: "daily" | "weekly" | "monthly" = "weekly") =>
    ({ url: `${SITE_URL}${path}`, lastModified: now, changeFrequency, priority });
  const pages = [
    page("/", 1, "daily"), page("/exams", 0.9, "daily"), page("/series", 0.9, "daily"), page("/demo", 0.9), page("/daily-quiz", 0.8, "daily"),
    page("/papers", 0.8), page("/syllabus", 0.8), page("/exam-info", 0.8, "daily"), page("/mock-tests", 0.8), page("/try", 0.7), page("/pyq", 0.8, "weekly"), page("/notices", 0.8, "daily"), page("/current-affairs", 0.7, "daily"), page("/research", 0.6, "weekly"), page("/guides", 0.8), page("/contact", 0.3, "monthly"),
    page("/help", 0.5, "monthly"), page("/help/hi", 0.4, "monthly"), page("/about", 0.4, "monthly"), page("/sample-result", 0.4, "monthly"),
    page("/terms", 0.1, "monthly"), page("/privacy", 0.1, "monthly"), page("/refund-policy", 0.1, "monthly"),
  ];
  const [exams, packs, notices, info, pyqExams, pyqIds, issues] = await Promise.all([api.examinations().catch(() => []), api.packs().catch(() => []),
    api.allNotices().catch(() => []), loadExams(true).catch(() => null), pyq.exams().catch(() => []), pyq.ids().catch(() => []), loadIssues()]);
  return [
    ...pages,
    ...KINDS.flatMap((k) => issues[k].map((i) => page(issuePath(k, i), 0.6))),
    ...exams.map((e) => page(`/mock-tests/${encodeURIComponent(e.code)}`, 0.8)),
    // the syllabus address of an exam with one paper only sends people on to that paper, which is listed below
    ...(info?.exams ?? []).filter((e) => !onlyPaper(papersOf(e)))
      .map((e) => page(`/syllabus/${encodeURIComponent(e.code)}`, 0.8)),
    ...exams.map((e) => page(`/guides/${encodeURIComponent(e.code)}`, 0.8)),
    ...(info?.exams ?? []).flatMap((e) => flowPages(e, info!.tests.filter((t) => t.exam_code === e.code)).map(([p, w]) => page(p, w))),
    ...packs.map((p) => page(`/series/${encodeURIComponent(p.slug)}`, 0.7)),
    ...exams.map((e) => page(`/try/${encodeURIComponent(e.code)}`, 0.5, "daily")),
    ...pyqExams.flatMap((e) => e.years.map((y) => page(`/pyq/${e.code}/${y.year}`, 0.6, "monthly"))),
    ...pyqIds.map((id) => page(`/pyq/q/${id}`, 0.5, "monthly")),
    ...notices.map((n) => ({ ...page(noticePath(n), 0.6, "monthly"), ...(n.published_on ? { lastModified: new Date(n.published_on) } : {}) })),
  ];
}

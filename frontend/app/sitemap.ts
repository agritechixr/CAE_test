import type { MetadataRoute } from "next";
import { slugify } from "@/components/ExamNav";
import { api } from "@/lib/api";
import { loadExams } from "@/lib/examinfo";
import { noticePath } from "@/lib/notices";
import { SITE_URL } from "@/lib/site";

export const dynamic = "force-dynamic";

/** Public pages for search engines: the main pages, each exam's pages and guide, each pack and each notice. */
export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const now = new Date();
  const page = (path: string, priority: number, changeFrequency: "daily" | "weekly" | "monthly" = "weekly") =>
    ({ url: `${SITE_URL}${path}`, lastModified: now, changeFrequency, priority });
  const pages = [
    page("/", 1, "daily"), page("/mock-tests", 0.9, "daily"), page("/series", 0.9, "daily"), page("/demo", 0.9), page("/daily-quiz", 0.8, "daily"),
    page("/papers", 0.8), page("/syllabus", 0.8), page("/notices", 0.8, "daily"), page("/current-affairs", 0.7, "daily"), page("/research", 0.6, "weekly"), page("/guides", 0.8), page("/contact", 0.3, "monthly"),
    page("/about", 0.4, "monthly"), page("/sample-result", 0.4, "monthly"),
    page("/terms", 0.1, "monthly"), page("/privacy", 0.1, "monthly"), page("/refund-policy", 0.1, "monthly"),
  ];
  const [exams, packs, notices, info] = await Promise.all([api.examinations().catch(() => []), api.packs().catch(() => []),
    api.allNotices().catch(() => []), loadExams(false).catch(() => null)]);
  return [
    ...pages,
    ...exams.map((e) => page(`/exams/${encodeURIComponent(e.code)}`, 0.8)),
    ...exams.flatMap((e) => ["mock-tests", "papers", "syllabus"].map((s) => page(`/${s}/${encodeURIComponent(e.code)}`, 0.8))),
    ...exams.map((e) => page(`/guides/${encodeURIComponent(e.code)}`, 0.8)),
    ...exams.flatMap((e) => ["pyq", "full", "chapter"].map((k) => page(`/mock-tests/${encodeURIComponent(e.code)}/${k}`, 0.7))),
    ...(info?.exams ?? []).flatMap((e) => e.subjects.map((s) => page(`/syllabus/${encodeURIComponent(e.code)}/${slugify(s.name)}`, 0.6))),
    ...packs.map((p) => page(`/series/${encodeURIComponent(p.slug)}`, 0.7)),
    ...notices.map((n) => ({ ...page(noticePath(n), 0.6, "monthly"), ...(n.published_on ? { lastModified: new Date(n.published_on) } : {}) })),
  ];
}

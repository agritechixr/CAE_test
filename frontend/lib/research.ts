// Research and development: agriculture research papers (farm machinery, computer vision, vision-language models,
// satellites, irrigation, soil and water conservation). Citation, link and our own note on why each matters.
import { call } from "@/lib/auth";
import type { IconName } from "@/components/Icon";
import type { SourceHealth } from "@/lib/notices";

export type PaperStatus = "pending" | "approved" | "hidden";
export type PublicPaper = {
  id: number; title: string; authors: string; venue: string | null; year: number; url: string; topic: string;
  summary: string | null; featured: boolean;
};
export type ResearchPage = { topics: { topic: string; count: number }[]; items: PublicPaper[] };
export type AdminPaper = PublicPaper & { source: string; status: PaperStatus; published_on: string | null; found_at: string };
export type AdminPaperPage = { items: AdminPaper[]; total: number; counts: Record<string, number>; sources: SourceHealth[]; topics: string[] };
export type PaperIn = { title: string; authors: string; venue: string | null; year: number; url: string; topic: string; summary: string | null; featured: boolean };
export type PaperChange = Partial<Pick<AdminPaper, "status" | "title" | "topic" | "summary" | "featured">>;

export const adminResearch = {
  list: (status: PaperStatus, page = 1) => call<AdminPaperPage>(`/admin/research?status=${status}&page=${page}`),
  change: (id: number, change: PaperChange) =>
    call<AdminPaper>(`/admin/research/${id}`, { method: "PATCH", body: JSON.stringify(change) }),
  add: (paper: PaperIn) => call<AdminPaper>("/admin/research", { method: "POST", body: JSON.stringify(paper) }),
  searchNow: () => call<Record<string, unknown>>("/admin/research/read", { method: "POST" }),
};

/** Short label, icon and colour per topic (colours are the site's card accents). */
export const TOPIC_STYLE: Record<string, { short: string; icon: IconName; tone: string }> = {
  "Farm machinery and robotics": { short: "Farm machinery", icon: "gear", tone: "amber" },
  "Computer vision": { short: "Computer vision", icon: "eye", tone: "green" },
  "Vision-language and AI models": { short: "VLM / AI", icon: "chip", tone: "violet" },
  "Satellite and remote sensing": { short: "Satellite", icon: "satellite", tone: "blue" },
  "Irrigation and water management": { short: "Irrigation", icon: "drop", tone: "teal" },
  "Soil and water conservation": { short: "Soil & water", icon: "sprout", tone: "brown" },
  "Reviews and surveys": { short: "Review", icon: "book", tone: "slate" },
  Other: { short: "Other", icon: "file", tone: "slate" },
};
export const topicStyle = (t: string) => TOPIC_STYLE[t] ?? TOPIC_STYLE.Other;
export const citation = (p: PublicPaper) => `${p.authors} · ${p.venue ? `${p.venue}, ` : ""}${p.year}`;
export const linkLabel = (url: string) =>
  url.includes("arxiv.org") ? "arXiv" : url.includes("doi.org") ? "DOI" : new URL(url).hostname.replace(/^www\./, "");

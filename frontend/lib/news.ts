// Agriculture current affairs: headlines read once a day from a few websites (or added by hand), shown only after
// an admin approves them. We keep the headline, a link and our own one-line summary, never the article text.
import { call } from "@/lib/auth";
import type { SourceHealth } from "@/lib/notices";

export type NewsStatus = "pending" | "approved" | "hidden";
export type PublicNews = {
  id: number; title: string; url: string; summary: string | null; category: string | null;
  source: string; source_name: string; news_date: string;
};
export type NewsMonthPage = { month: string | null; months: { month: string; count: number }[]; items: PublicNews[] };
export type AdminNews = PublicNews & { status: NewsStatus; found_at: string; decided_at: string | null };
export type AdminNewsPage = {
  items: AdminNews[]; total: number; counts: Record<string, number>; sources: SourceHealth[]; categories: string[];
};
export type NewsIn = { title: string; url: string; summary: string | null; category: string | null; news_date: string | null };
export type NewsChange = Partial<Pick<AdminNews, "status" | "title" | "summary" | "category" | "news_date">>;

export const adminNews = {
  list: (status: NewsStatus, page = 1) => call<AdminNewsPage>(`/admin/current-affairs?status=${status}&page=${page}`),
  change: (id: number, change: NewsChange) =>
    call<AdminNews>(`/admin/current-affairs/${id}`, { method: "PATCH", body: JSON.stringify(change) }),
  add: (item: NewsIn) => call<AdminNews>("/admin/current-affairs", { method: "POST", body: JSON.stringify(item) }),
  readNow: () => call<Record<string, unknown>[]>("/admin/current-affairs/read", { method: "POST" }),
};

export const monthName = (ym: string) =>
  new Date(`${ym}-01T00:00:00`).toLocaleDateString("en-IN", { month: "long", year: "numeric" });
export const dayName = (iso: string) =>
  new Date(`${iso}T00:00:00`).toLocaleDateString("en-IN", { day: "numeric", month: "short" });

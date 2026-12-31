// The current-affairs magazine: daily, weekly and monthly issues made from the approved news (backend app/news/issues.py).
import { API_URL } from "@/lib/api";
import type { PublicNews } from "@/lib/news";

export const KINDS = ["daily", "weekly", "monthly"] as const;
export type Kind = (typeof KINDS)[number];
export type Issue = { first: string; last: string; count: number };
export type Issues = Record<Kind, Issue[]>;
export type IssuePage = Issue & { kind: Kind; items: PublicNews[]; others: Issue[] };

export const isKind = (k: string): k is Kind => (KINDS as readonly string[]).includes(k);
export const KIND_NAME: Record<Kind, string> = {
  daily: "Daily current affairs", weekly: "Weekly magazine", monthly: "Monthly magazine",
};

const get = async <T>(path: string): Promise<T | null> => {
  const res = await fetch(`${API_URL}/api/v1/current-affairs/issues${path}`, { cache: "no-store" }).catch(() => null);
  return res?.ok ? res.json() : null;
};
export const loadIssues = async (): Promise<Issues> => (await get<Issues>("")) ?? { daily: [], weekly: [], monthly: [] };
export const loadIssue = (kind: Kind, first?: string) =>
  first && !/^20\d\d-\d\d-\d\d$/.test(first) ? Promise.resolve(null) : get<IssuePage>(`/${kind}${first ? `?first=${first}` : ""}`);

const say = (iso: string, o: Intl.DateTimeFormatOptions) => new Date(`${iso}T00:00:00`).toLocaleDateString("en-IN", o);

/** "30 December 2026", "21 to 27 December 2026" or "December 2026". */
export function issueDate(kind: Kind, i: Pick<Issue, "first" | "last">): string {
  const full = { day: "numeric", month: "long", year: "numeric" } as const;
  if (kind === "monthly") return say(i.first, { month: "long", year: "numeric" });
  if (kind === "daily") return say(i.first, full);
  const from = i.first.slice(0, 7) === i.last.slice(0, 7) ? say(i.first, { day: "numeric" })
    : say(i.first, i.first.slice(0, 4) === i.last.slice(0, 4) ? { day: "numeric", month: "long" } : full);
  return `${from} to ${say(i.last, full)}`;
}
export const issuePath = (kind: Kind, i?: Pick<Issue, "first">) => `/current-affairs/${kind}${i ? `/${i.first}` : ""}`;

/** "ICAR news", "The Hindu", or the website's name for an item added by hand. */
export const sourceName = (n: PublicNews) =>
  n.source === "manual" ? new URL(n.url).hostname.replace(/^www\./, "") : n.source_name.replace(/ \(.*\)$|, .*$/, "");

/** The look of an issue. It is kept here, not in globals.css, because the downloaded file carries it along. */
export const MAG_CSS = `
.mag{max-width:820px;margin:0 auto;background:#fff;color:#1d2a1f;border:1px solid #dde3da;border-radius:14px;overflow:hidden;line-height:1.6}
.mag-top{background:#24572f;color:#fff;padding:26px 28px}
.mag-top p{margin:0;color:#dcebdd}
.mag-top h1{margin:4px 0 6px;font-size:1.9rem;line-height:1.2;color:#fff}
.mag-in{padding:8px 28px 24px}
.mag h2{margin:26px 0 4px;font-size:1.2rem;color:#24572f;border-bottom:2px solid #f0b429;padding-bottom:6px}
.mag article{padding:14px 0;border-bottom:1px solid #e6ebe3;break-inside:avoid}
.mag h3{margin:0 0 4px;font-size:1.05rem;line-height:1.4}
.mag article p{margin:0 0 4px}
.mag small{color:#5b6b5e}
.mag a{color:#24572f}
.mag ul{margin:10px 0 0;padding-left:20px}
.mag li{margin:0 0 9px;break-inside:avoid}
.mag-end{break-inside:avoid;margin:26px 0 0;padding:14px 16px;background:#eef5ef;border-radius:10px;font-size:.95rem}
@media(max-width:560px){.mag-top{padding:20px 18px}.mag-in{padding:4px 18px 20px}.mag-top h1{font-size:1.5rem}}
@media print{.mag{border:0;max-width:none}.mag-top{print-color-adjust:exact;-webkit-print-color-adjust:exact}}
`;

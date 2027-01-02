// The owner's tracking pages (Admin > Overview and People).
import { call } from "@/lib/auth";

export type Daily = { date: string; visitors: number; page_views: number; signups: number; orders: number; revenue_paise: number; tests: number };

export type PersonRow = {
  id: string; name: string; email: string; phone: string; is_active: boolean;
  primary_exam: string | null; exams: string[]; preparing?: string | null;
  signed_up: string | null; last_login: string | null; last_seen: string | null; last_active: string | null;
  page_views: number; tests_started: number; tests_finished: number; best_pct: number | null; avg_pct: number | null;
  paid_orders: number; spent_paise: number; packs: string[]; unpaid_checkouts: string[];
  lead_score: number; lead_reasons: string[]; tags: string[];
};

export type Overview = {
  generated_at: string; days: number;
  kpis: {
    online_now: number; visitors_today: number; visitors_period: number; new_visitors_period: number;
    page_views_period: number; students_total: number; signups_today: number; signups_period: number;
    logins_today: number; customers_total: number; orders_period: number; revenue_period_paise: number;
    revenue_total_paise: number; tests_period: number; tests_finished_period: number; unpaid_checkouts: number;
    open_messages: number; open_reports: number; active_packs: number;
  };
  daily: Daily[];
  funnel: { visitors: number; signed_up: number; took_a_test: number; started_checkout: number; paid: number };
  sales_by_pack: { pack: string; orders: number; revenue_paise: number }[];
  recent_orders: { at: string; user_id: string; name: string | null; pack: string | null; amount_paise: number;
    discount_paise: number; status: string; provider: string; failure_reason: string | null }[];
  top_tests: { title: string; attempts: number }[];
  top_pages: { path: string; views: number }[];
  sources: { source: string; visitors: number }[];
  devices: { device: string; visitors: number }[];
  countries: { country: string; visitors: number }[];
  exams: { exam: string; students: number }[];
  online: { name: string | null; user_id: string | null; path: string; device: string; country: string | null; at: string }[];
  activity: { at: string; kind: string; user_id: string | null; text: string }[];
  leads: PersonRow[];
};

export type PeoplePage = { items: PersonRow[]; total: number; counts: Record<string, number> };

export type PersonDetail = PersonRow & {
  email_verified: boolean; phone_verified: boolean;
  orders: { at: string; paid_at: string | null; pack: string | null; amount_paise: number; discount_paise: number;
    status: string; provider: string; failure_reason: string | null }[];
  packs_access: { pack: string; source: string; valid_until: string; active: boolean }[];
  attempts: { id: string; test: string; status: string; started_at: string; submitted_at: string | null;
    score: number | null; max_score: number | null; correct: number | null; incorrect: number | null }[];
  visits: { at: string; path: string; device: string; referrer: string | null }[];
  messages: { at: string; message: string; handled: boolean }[];
  question_reports: number;
  journey: Journey;
};

export type JourneyEvent = {
  at: string; kind: string; label: string; detail?: string; path?: string; device?: string; from?: string | null;
  logged_in?: boolean; attempt?: string;
};

export type Journey = {
  summary: { visits: number; pages: number; pages_logged_out: number; minutes_total: number; minutes_avg: number;
    pages_per_visit: number; first_visit: string | null; last_visit: string | null; first_source: string | null };
  visits: { start: string; end: string; pages: number; minutes: number }[];
  daily: { date: string; pages: number; tests: number; minutes: number }[];
  hours: number[];
  weekdays: number[];
  devices: Record<string, number>;
  sources: [string, number][];
  interests: { exams: [string, number][]; packs: [string, number][]; tests_opened_not_started: [string, number][];
    chapters: [string, number][] };
  hints: string[];
  events: JourneyEvent[];
  events_total: number;
};

export type LeaderTest = {
  id: string; test: string; exam: string; kind: string; at: string; finished: boolean; time_ran_out: boolean; try: number;
  score: number | null; max_score: number | null; pct: number | null; correct: number | null; wrong: number | null;
  blank: number | null; minutes: number | null;
};
export type LeaderRow = {
  user_id: string; name: string; rank: number | null; finished: number; open: number; average: number | null;
  best: number | null; correct: number; wrong: number; minutes: number; last: string; tests: LeaderTest[];
};
export type Leaderboard = {
  period: string; students: number; finished: number; open: number; average: number | null; rows: LeaderRow[];
};

export const owner = {
  leaderboard: (period: string) => call<Leaderboard>(`/admin/owner/leaderboard?period=${period}`),
  overview: (days: number) => call<Overview>(`/admin/owner/overview?days=${days}`),
  people: (q: string, show: string, sort: string) =>
    call<PeoplePage>(`/admin/owner/people?${new URLSearchParams({ q, show, sort })}`),
  person: (id: string) => call<PersonDetail>(`/admin/owner/people/${encodeURIComponent(id)}`),
  csvUrl: (show: string) => `/api/v1/admin/owner/people.csv?show=${encodeURIComponent(show)}`,
};

export const rupees = (paise: number) => `₹${(paise / 100).toLocaleString("en-IN", { maximumFractionDigits: 0 })}`;

export function ago(iso: string | null | undefined): string {
  if (!iso) return "—";
  const s = Math.max(0, (Date.now() - new Date(iso).getTime()) / 1000);
  if (s < 60) return "just now";
  if (s < 3600) return `${Math.floor(s / 60)} min ago`;
  if (s < 86400) return `${Math.floor(s / 3600)} h ago`;
  if (s < 86400 * 30) return `${Math.floor(s / 86400)} d ago`;
  return new Date(iso).toLocaleDateString("en-IN", { dateStyle: "medium" });
}

export const when = (iso: string | null | undefined) =>
  iso ? new Date(iso).toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short" }) : "—";

/** Asks a student who has taken a test for their opinion, for WhatsApp. */
export function feedbackText(p: { name: string }): string {
  const word = p.name.trim().split(/\s+/)[0];
  const first = word.charAt(0).toUpperCase() + word.slice(1).toLowerCase(); // VINEETA -> Vineeta
  return `Hi ${first}! 👋 Thank you for practising on AgriEngg Mock Tests.\n\n`
    + "How was your experience? Please tell us one thing you liked and one thing we should improve.\n\n"
    + "Your reply will help us make better tests for you. 🙏";
}

/** A short offer message, for WhatsApp or email. */
export function offerText(p: { name: string; unpaid_checkouts: string[] }): string {
  const first = p.name.split(" ")[0];
  const pack = p.unpaid_checkouts[0];
  return pack
    ? `Hi ${first}, this is AgriEngg Mock Tests. We saw you were interested in ${pack}. Here is a special offer for you: `
    : `Hi ${first}, this is AgriEngg Mock Tests. Thank you for practising with us! Here is a special offer for you: `;
}

// Exam notifications read from official websites. Shown on the home page only after an admin approves them.
import { call } from "@/lib/auth";

export type NoticeStatus = "pending" | "approved" | "hidden";

export type AdminNotice = {
  id: number; title: string; url: string; exam_code: string | null; source: string;
  published_on: string | null; status: NoticeStatus; relevant: boolean; show_until: string | null;
  found_at: string; decided_at: string | null; telegram_at: string | null;
};
export type SourceHealth = {
  code: string; name: string; group: string; url: string; last_run_at: string | null; last_ok_at: string | null;
  last_found: number; last_new: number; last_error: string | null; warning: string | null;
};
export type NoticePage = {
  items: AdminNotice[]; total: number; counts: Record<string, number>; sources: SourceHealth[];
  telegram: boolean; // the bot is set up
  by_hand: { name: string; url: string }[];
};
export type NoticeIn = {
  title: string; url: string; exam_code: string | null; published_on: string | null; show_until: string | null;
};
export type NoticeChange = Partial<Pick<AdminNotice, "status" | "title" | "exam_code" | "published_on" | "show_until">>;

export const EXAM_LABELS: Record<string, string> = {
  BPSC_AE: "BPSC AE", BPSC_CCE: "BPSC CCE", CWC_MT_TECH: "CWC AM", GATE_AG: "GATE AG", ICAR_PG: "ICAR PG", ICAR_T3_T4: "ICAR T-3/T-4",
  RPSC_AE: "RPSC AAE", STATE_AE: "State AE", UPPSC_AE: "UPPSC AE", UPSC_IES: "UPSC",
  UPSSSC_JE_AG: "UPSSSC JE", MPESB_G3_AE: "MPESB Sub Engineer", NSC_DT_AE: "NSC Diploma Trainee", OICL_AO_AG: "OICL AO",
};

export const adminNotices = {
  list: (status: NoticeStatus, relevantOnly: boolean, page = 1) =>
    call<NoticePage>(`/admin/notices?status=${status}&relevant_only=${relevantOnly}&page=${page}`),
  change: (id: number, change: NoticeChange) =>
    call<AdminNotice>(`/admin/notices/${id}`, { method: "PATCH", body: JSON.stringify(change) }),
  add: (notice: NoticeIn) =>
    call<AdminNotice>("/admin/notices", { method: "POST", body: JSON.stringify(notice) }),
  share: (id: number) =>
    call<{ notice: AdminNotice; sent: number; chats: number }>(`/admin/notices/${id}/telegram`, { method: "POST" }),
  readNow: () => call<Record<string, unknown>[]>("/admin/notices/read", { method: "POST" }),
};

/** A notice's own page: /notices/12-gate-2027-admit-card-released (the number is what counts; the words help Google). */
export function noticePath(n: { id: number; title: string }): string {
  const words = n.title.toLowerCase().normalize("NFKD").replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 70).replace(/-+$/, "");
  return `/notices/${n.id}${words ? `-${words}` : ""}`;
}

export const noticeDate = (iso: string) =>
  new Date(`${iso}T00:00:00`).toLocaleDateString("en-IN", { day: "numeric", month: "long", year: "numeric" });

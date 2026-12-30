// Admin: students' reports on questions.
import { call } from "@/lib/auth";
import type { ReportReason, ReportStatus } from "@/lib/tests";

export type AdminReport = {
  id: number;
  question_public_id: string;
  question_code: string;
  question_stem: string;
  test_title: string | null;
  question_number: number | null;
  reason: ReportReason;
  comment: string | null;
  status: ReportStatus;
  admin_reply: string | null;
  reporter_name: string | null;
  created_at: string;
  resolved_at: string | null;
  reports_on_question: number;
};

export type ReportPage = { items: AdminReport[]; total: number; counts: Record<ReportStatus, number> };

export type ApplyResult = { tests_updated: string[]; tests_skipped: string[]; attempts_remarked: number; reports_closed: number };

const json = (method: string, body: unknown): RequestInit => ({ method, body: JSON.stringify(body) });

export const adminReports = {
  list: (params: { status?: ReportStatus | "reviewed"; reason?: ReportReason | ""; page?: number }) => {
    const qs = new URLSearchParams();
    qs.set("status", params.status ?? "open");
    if (params.reason) qs.set("reason", params.reason);
    if (params.page) qs.set("page", String(params.page));
    return call<ReportPage>(`/admin/reports?${qs}`);
  },
  forQuestion: (publicId: string) => call<AdminReport[]>(`/admin/questions/${publicId}/reports`),
  resolve: (id: number, status: ReportStatus, admin_reply: string | null) =>
    call<AdminReport>(`/admin/reports/${id}`, json("PATCH", { status, admin_reply })),
  applyToTests: (publicId: string, admin_reply: string | null) =>
    call<ApplyResult>(`/admin/questions/${publicId}/apply-to-tests`, json("POST", { status: "fixed", admin_reply })),
};

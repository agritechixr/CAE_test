// Student reviews (shown after an admin approves them) and phone / browser notifications.
import { call } from "@/lib/auth";

export type ReviewStatus = "pending" | "approved" | "rejected";
export type PublicReview = { name: string; exam_code: string | null; rating: number; text: string; tests_taken: number; created_at: string };
export type AdminReview = PublicReview & { id: number; status: ReviewStatus; updated_at: string; decided_at: string | null };
export type MyReview = { can_review: boolean; tests_taken: number; review: AdminReview | null };
export type AdminReviewPage = { items: AdminReview[]; counts: Record<ReviewStatus, number> };

export const reviews = {
  mine: () => call<MyReview>("/me/review"),
  save: (body: { rating: number; text: string; exam_code?: string | null }) =>
    call<MyReview>("/me/review", { method: "PUT", body: JSON.stringify(body) }),
};

export const adminReviews = {
  list: (status: ReviewStatus) => call<AdminReviewPage>(`/admin/reviews?status=${status}`),
  decide: (id: number, status: ReviewStatus) =>
    call<AdminReview>(`/admin/reviews/${id}`, { method: "PATCH", body: JSON.stringify({ status }) }),
};

export const pushApi = {
  key: () => call<{ key: string | null }>("/push/key"),
  subscribe: (sub: PushSubscriptionJSON) => call<{ subscribed: boolean }>("/push/subscribe", { method: "POST", body: JSON.stringify(sub) }),
  unsubscribe: (endpoint: string) => call<{ subscribed: boolean }>("/push/unsubscribe", { method: "POST", body: JSON.stringify({ endpoint }) }),
};

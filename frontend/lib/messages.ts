// Admin: messages sent through the contact form.
import { call } from "@/lib/auth";

export type ContactMessage = {
  id: number; name: string; phone: string; email: string; message: string;
  page: string | null; handled: boolean; created_at: string;
};
export type MessagePage = { items: ContactMessage[]; total: number; open: number };

export const adminMessages = {
  list: (handled: boolean | null, page = 1) =>
    call<MessagePage>(`/admin/messages?${handled === null ? "" : `handled=${handled}&`}page=${page}`),
  mark: (id: number, handled: boolean) =>
    call<ContactMessage>(`/admin/messages/${id}`, { method: "PATCH", body: JSON.stringify({ handled }) }),
};

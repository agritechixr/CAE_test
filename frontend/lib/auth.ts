// Browser-side calls to the auth API (through the /api proxy).

/** student: the default; tester: opens every test free to check it; admin: also runs the site. */
export type Role = "student" | "tester" | "admin";

export type User = {
  id: string;
  name: string;
  email: string;
  phone: string;
  role: Role | string;
  email_verified: boolean;
  phone_verified: boolean;
  exam_codes: string[];
  primary_exam: string | null;
  home_path?: string | null;
  home_label?: string | null;
  created_at: string;
  preparing?: string | null;
};

/** The optional "Preparing for" choice at signup. */
export const PREPARING: { value: string; label: string }[] = [
  { value: "GATE", label: "GATE" },
  { value: "ICAR", label: "ICAR" },
  { value: "STATE_PCS", label: "State PCS" },
  { value: "PSU", label: "PSU" },
  { value: "OTHER", label: "Others" },
];
export const preparingLabel = (v?: string | null) => PREPARING.find((p) => p.value === v)?.label ?? null;

export type AdminUser = User & { is_active: boolean; last_login_at: string; last_seen_at: string };

export type Contact = "email" | "phone";

export type MyExams = {
  primary_exam: string | null;
  examinations: { code: string; name: string; short_name: string; category: string | null }[];
};

export type OtpSent = {
  message: string;
  channel: "email" | "phone";
  destination: string;
  expires_in_seconds: number;
  resend_after_seconds: number;
  can_correct_email?: boolean;
  dev_otp: string | null;
};

export class ApiError extends Error {
  constructor(message: string, public status: number, public retryAfter?: number) {
    super(message);
  }
}

export function errorMessage(detail: unknown): string {
  if (typeof detail === "string") return detail;
  // FastAPI validation errors: [{ loc, msg }]
  if (Array.isArray(detail) && detail.length > 0) {
    return detail.map((d) => String(d?.msg ?? "").replace(/^Value error, /, "")).join(" ");
  }
  return "Something went wrong. Please try again.";
}

export async function call<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`/api/v1${path}`, {
    ...init,
    headers: { "content-type": "application/json", ...(init?.headers ?? {}) },
    credentials: "same-origin",
    cache: "no-store",
  });
  if (res.status === 204) return undefined as T;
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const retry = Number(res.headers.get("retry-after")) || undefined;
    throw new ApiError(errorMessage(data.detail), res.status, retry);
  }
  return data as T;
}

const post = (body: unknown): RequestInit => ({ method: "POST", body: JSON.stringify(body) });

export const auth = {
  signup: (body: { name: string; email: string; phone: string; password: string; preparing?: string }) =>
    call<{ user: User; message: string }>("/auth/signup", post(body)),
  requestOtp: (identifier: string) => call<OtpSent>("/auth/otp/request", post({ identifier })),
  correctEmail: (identifier: string, password: string, new_email: string) =>
    call<OtpSent>("/auth/email/correct", post({ identifier, password, new_email })),
  googleClientId: () => call<{ client_id: string }>("/auth/google"),
  google: (credential: string, phone?: string, preparing?: string) =>
    call<{ user: User | null; needs_phone: boolean; name: string; email: string }>("/auth/google",
      post({ credential, phone, preparing: preparing || undefined })),
  verifyOtp: (identifier: string, otp: string) => call<User>("/auth/otp/verify", post({ identifier, otp })),
  forgotPassword: (identifier: string) => call<OtpSent>("/auth/password/forgot", post({ identifier })),
  resetPassword: (identifier: string, otp: string, new_password: string) =>
    call<{ message: string }>("/auth/password/reset", post({ identifier, otp, new_password })),
  logout: () => call<void>("/auth/logout", { method: "POST" }),

  me: () => call<User>("/me"),
  updateProfile: (name: string) => call<User>("/me", { method: "PATCH", body: JSON.stringify({ name }) }),
  changePassword: (current_password: string, new_password: string) =>
    call<User>("/me/password", post({ current_password, new_password })),
  requestVerification: (kind: Contact) => call<OtpSent>("/me/verify/request", post({ kind })),
  confirmVerification: (kind: Contact, otp: string) => call<User>("/me/verify/confirm", post({ kind, otp })),
  requestContactChange: (kind: Contact, value: string, current_password: string) =>
    call<OtpSent>("/me/contact/request", post({ kind, value, current_password })),
  confirmContactChange: (kind: Contact, otp: string) => call<User>("/me/contact/confirm", post({ kind, otp })),
  myExams: () => call<MyExams>("/me/exams"),
  selectExams: (exam_codes: string[], primary_exam: string | null) =>
    call<MyExams>("/me/exams", { method: "PUT", body: JSON.stringify({ exam_codes, primary_exam }) }),

  setHome: (path: string, label: string) =>
    call<User>("/me/home", { method: "PUT", body: JSON.stringify({ path, label }) }),
  clearHome: () => call<User>("/me/home", { method: "DELETE" }),

  adminUsers: (q = "") => call<AdminUser[]>(`/admin/users?q=${encodeURIComponent(q)}`),
  adminUpdateUser: (id: string, changes: { is_active?: boolean; role?: Role }) =>
    call<AdminUser>(`/admin/users/${encodeURIComponent(id)}`, { method: "PATCH", body: JSON.stringify(changes) }),
};

/** Only same-site relative paths, so ?next= cannot send people to another website. */
export function safeNext(next: string | null, fallback = "/student"): string {
  return next && next.startsWith("/") && !next.startsWith("//") && !next.startsWith("/\\") ? next : fallback;
}

export const AUTH_CHANGED = "auth-changed";
export const announceAuthChange = () => window.dispatchEvent(new Event(AUTH_CHANGED));

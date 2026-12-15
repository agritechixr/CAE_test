// Browser-side calls to the auth API (through the /api proxy).

export type User = {
  id: string;
  name: string;
  email: string;
  phone: string;
  role: string;
  email_verified: boolean;
  phone_verified: boolean;
};

export type OtpSent = {
  message: string;
  channel: "email" | "phone";
  destination: string;
  expires_in_seconds: number;
  resend_after_seconds: number;
  dev_otp: string | null;
};

export class ApiError extends Error {
  constructor(message: string, public status: number, public retryAfter?: number) {
    super(message);
  }
}

function errorMessage(detail: unknown): string {
  if (typeof detail === "string") return detail;
  // FastAPI validation errors: [{ loc, msg }]
  if (Array.isArray(detail) && detail.length > 0) {
    return detail.map((d) => String(d?.msg ?? "").replace(/^Value error, /, "")).join(" ");
  }
  return "Something went wrong. Please try again.";
}

async function call<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`/api/v1/auth${path}`, {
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

export const auth = {
  signup: (body: { name: string; email: string; phone: string; password: string }) =>
    call<{ user: User; message: string }>("/signup", { method: "POST", body: JSON.stringify(body) }),
  requestOtp: (identifier: string) =>
    call<OtpSent>("/otp/request", { method: "POST", body: JSON.stringify({ identifier }) }),
  verifyOtp: (identifier: string, otp: string) =>
    call<User>("/otp/verify", { method: "POST", body: JSON.stringify({ identifier, otp }) }),
  me: () => call<User>("/me"),
  logout: () => call<void>("/logout", { method: "POST" }),
};

export const AUTH_CHANGED = "auth-changed";
export const announceAuthChange = () => window.dispatchEvent(new Event(AUTH_CHANGED));

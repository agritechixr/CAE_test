// Test series: catalogue, buying with Razorpay, purchase history, and admin management.
import { call } from "@/lib/auth";
import type { TestKind } from "@/lib/tests";

export type EntitlementSource = "purchase" | "free" | "admin_grant";
export type OrderStatus = "created" | "paid" | "failed" | "refunded";

export const SOURCE_LABEL: Record<EntitlementSource, string> = {
  purchase: "Purchased",
  free: "Free access",
  admin_grant: "Given by admin",
};

export const ORDER_LABEL: Record<OrderStatus, string> = {
  created: "Not paid",
  paid: "Paid",
  failed: "Failed",
  refunded: "Refunded",
};

/** ₹1,234 or ₹1,234.50 from paise. */
export function rupees(paise: number): string {
  const r = paise / 100;
  return "₹" + r.toLocaleString("en-IN", { minimumFractionDigits: paise % 100 ? 2 : 0, maximumFractionDigits: 2 });
}

export const dateIN = (iso: string) => new Date(iso).toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" });

export function daysLeft(iso: string): number {
  return Math.max(0, Math.ceil((new Date(iso).getTime() - Date.now()) / 86_400_000));
}

/** Free access is shown without an end date or days left (the owner decides its length later), except in its last 30 days. */
export const noEndShown = (a: { source: EntitlementSource; valid_until: string }) => a.source === "free" && daysLeft(a.valid_until) > 30;

export type Access = { valid_from: string; valid_until: string; active: boolean; source: EntitlementSource };

export type SeriesCard = {
  slug: string;
  title: string;
  exam_code: string;
  exam_name: string;
  description: string | null;
  price_paise: number;
  validity_days: number;
  is_free: boolean;
  test_count: number;
  free_tests: number;
  access: Access | null;
  contents: { previous_year?: number; full_length?: number; chapter?: number };
  /** Of those, the tests open today (the same counts the Mock tests page shows). */
  open_contents?: { previous_year?: number; full_length?: number; chapter?: number };
  coming?: number;
  offer_code: string | null;
  offer_price_paise: number | null;
  admin_view?: boolean; // an admin or tester is viewing: every test is open without buying
};

export type SeriesTest = {
  slug: string;
  title: string;
  kind: TestKind;
  question_count: number;
  duration_minutes: number;
  is_free: boolean;
  available_from: string | null;
};

export type SeriesDetail = SeriesCard & {
  tests: SeriesTest[]; payments_mode: "razorpay" | "upi" | "fake"; upi_id?: string | null; upi_name?: string | null;
};

export type Quote = {
  list_price_paise: number;
  discount_paise: number;
  amount_paise: number;
  coupon_code: string | null;
  validity_days: number;
};

export type Checkout = {
  order_id: string;
  status: OrderStatus;
  provider: string;
  amount_paise: number;
  currency: string;
  razorpay_order_id: string | null;
  key_id: string | null;
  business_name: string;
  description: string;
  prefill: { name?: string; email?: string; contact?: string };
};

export type Order = {
  order_id: string;
  series_slug: string;
  series_title: string;
  status: OrderStatus;
  list_price_paise: number;
  discount_paise: number;
  amount_paise: number;
  coupon_code: string | null;
  validity_days: number | null;
  created_at: string;
  paid_at: string | null;
  payment_id: string | null;
  failure_reason: string | null;
};

export type MyAccess = {
  series_slug: string;
  series_title: string;
  exam_name: string;
  valid_from: string;
  valid_until: string;
  active: boolean;
  source: EntitlementSource;
};

const json = (method: string, body: unknown): RequestInit => ({ method, body: JSON.stringify(body) });

export const series = {
  list: (exam?: string) => call<SeriesCard[]>(`/series${exam ? `?exam=${encodeURIComponent(exam)}` : ""}`),
  get: (slug: string) => call<SeriesDetail>(`/series/${slug}`),
  earlyOffer: () => call<{ total: number; left: number } | null>("/early-offer"),
  claimEarly: () => call<string[]>("/early-offer/claim", { method: "POST" }),
  enroll: (slug: string) => call<MyAccess>(`/series/${slug}/enroll`, { method: "POST" }),
  quote: (slug: string, coupon_code: string | null) => call<Quote>(`/series/${slug}/quote`, json("POST", { coupon_code })),
  order: (slug: string, coupon_code: string | null, idempotency_key: string) =>
    call<Checkout>(`/series/${slug}/orders`, json("POST", { coupon_code, idempotency_key })),
  verify: (orderId: string, body: { razorpay_order_id: string; razorpay_payment_id: string; razorpay_signature: string }) =>
    call<Order>(`/orders/${orderId}/verify`, json("POST", body)),
  upiClaim: (slug: string, body: { utr: string; phone: string; amount_rupees: number }) =>
    call<{ message: string }>(`/series/${slug}/upi-claim`, json("POST", body)),
  simulate: (orderId: string) => call<Order>(`/orders/${orderId}/simulate-payment`, { method: "POST" }),
  myOrders: () => call<Order[]>("/me/orders"),
  myAccess: () => call<MyAccess[]>("/me/access"),
};

// ---------------- Razorpay Checkout ----------------

type RazorpayResponse = { razorpay_order_id: string; razorpay_payment_id: string; razorpay_signature: string };
type RazorpayCtor = new (options: Record<string, unknown>) => { open(): void; on(event: string, fn: (r: unknown) => void): void };

declare global {
  interface Window {
    Razorpay?: RazorpayCtor;
  }
}

function loadCheckoutJs(): Promise<RazorpayCtor> {
  if (window.Razorpay) return Promise.resolve(window.Razorpay);
  return new Promise((resolve, reject) => {
    const s = document.createElement("script");
    s.src = "https://checkout.razorpay.com/v1/checkout.js";
    s.async = true;
    s.onload = () => (window.Razorpay ? resolve(window.Razorpay) : reject(new Error("Razorpay did not load.")));
    s.onerror = () => reject(new Error("Could not load Razorpay. Check your internet connection."));
    document.body.appendChild(s);
  });
}

/** Opens Razorpay Checkout. Resolves with the signed response, or null if the student closed it. */
export async function payWithRazorpay(c: Checkout): Promise<RazorpayResponse | null> {
  const Razorpay = await loadCheckoutJs();
  return new Promise((resolve, reject) => {
    const rzp = new Razorpay({
      key: c.key_id,
      order_id: c.razorpay_order_id,
      amount: c.amount_paise,
      currency: c.currency,
      name: c.business_name,
      description: c.description,
      prefill: c.prefill,
      theme: { color: "#2f6b3a" },
      handler: (r: RazorpayResponse) => resolve(r),
      modal: { ondismiss: () => resolve(null) },
    });
    rzp.on("payment.failed", (r: unknown) => {
      const err = (r as { error?: { description?: string } })?.error;
      reject(new Error(err?.description || "The payment failed."));
    });
    rzp.open();
  });
}

// ---------------- admin ----------------

export type AdminSeriesItem = {
  test_id: number;
  title: string;
  status: string;
  kind: TestKind;
  is_free: boolean;
  available_from: string | null;
};

export type AdminSeries = {
  id: number;
  slug: string;
  title: string;
  exam_code: string;
  exam_name: string;
  description: string | null;
  price_paise: number;
  validity_days: number;
  is_free: boolean;
  is_active: boolean;
  items: AdminSeriesItem[];
  students_with_access: number;
  paid_orders: number;
  revenue_paise: number;
  warnings: string[];
};

export type SeriesIn = {
  title: string;
  exam_code: string;
  description: string | null;
  price_rupees: number;
  validity_days: number;
  is_free: boolean;
  is_active: boolean;
  items: { test_id: number; available_from: string | null }[];
};

export type CouponKind = "percent" | "flat";

export type CouponIn = {
  code: string;
  kind: CouponKind;
  value: number;
  max_discount_rupees: number | null;
  min_order_rupees: number | null;
  series_slug: string | null;
  max_redemptions: number | null;
  valid_from: string | null;
  valid_until: string | null;
  is_active: boolean;
  student?: string | null; // email or mobile of the only student who can use it
};

export type Coupon = {
  id: number;
  code: string;
  kind: CouponKind;
  value: number;
  max_discount_paise: number | null;
  min_order_paise: number | null;
  series_slug: string | null;
  max_redemptions: number | null;
  redemptions: number;
  valid_from: string | null;
  valid_until: string | null;
  is_active: boolean;
  student: string | null;
};

export type AdminOrder = Order & {
  user_id: string;
  user_name: string | null;
  user_email: string | null;
  provider: string;
  razorpay_order_id: string | null;
};

export type Sales = {
  paid_orders: number;
  revenue_paise: number;
  refunded_orders: number;
  pending_orders: number;
  failed_orders: number;
  active_students: number;
};

export type AccessRow = {
  user_id: string;
  user_name: string | null;
  user_email: string | null;
  series_slug: string;
  series_title: string;
  source: EntitlementSource;
  valid_from: string;
  valid_until: string;
  active: boolean;
  note: string | null;
};

export const adminSeries = {
  list: () => call<AdminSeries[]>("/admin/series"),
  get: (id: number | string) => call<AdminSeries>(`/admin/series/${id}`),
  create: (body: SeriesIn) => call<AdminSeries>("/admin/series", json("POST", body)),
  update: (id: number, body: SeriesIn) => call<AdminSeries>(`/admin/series/${id}`, json("PUT", body)),
  remove: (id: number) => call<void>(`/admin/series/${id}`, { method: "DELETE" }),
  coupons: () => call<Coupon[]>("/admin/coupons"),
  createCoupon: (body: CouponIn) => call<Coupon>("/admin/coupons", json("POST", body)),
  updateCoupon: (id: number, body: CouponIn) => call<Coupon>(`/admin/coupons/${id}`, json("PUT", body)),
  orders: (status?: OrderStatus) => call<AdminOrder[]>(`/admin/orders${status ? `?status=${status}` : ""}`),
  sales: () => call<Sales>("/admin/sales"),
  access: (seriesSlug?: string) => call<AccessRow[]>(`/admin/access${seriesSlug ? `?series=${seriesSlug}` : ""}`),
  grant: (body: { identifier: string; series_slug: string; days: number; note: string | null }) =>
    call<AccessRow>("/admin/access/grant", json("POST", body)),
  revoke: (body: { user_id: string; series_slug: string; note: string | null }) =>
    call<AccessRow>("/admin/access/revoke", json("POST", body)),
};

/** Every pack, fetched once per page load and shared (exam cards and pack boxes). `fresh` drops the copy. */
let packCache: Promise<SeriesCard[]> | null = null;
export function packList(fresh = false): Promise<SeriesCard[]> {
  if (fresh) packCache = null;
  return (packCache ??= series.list().catch(() => []));
}


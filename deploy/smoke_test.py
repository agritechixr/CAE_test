"""Smoke test a deployed site from outside: HTTPS, headers, public pages and API, locked-down
endpoints, webhook signature check. Safe to run against the live site (it creates nothing).

    python3 deploy/smoke_test.py https://mocktests.example.in

Needs only `httpx` (pip install httpx). Exit code 0 = all checks passed.
"""
import sys

import httpx

failures: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(("PASS " if ok else "FAIL ") + name + (f" ({detail})" if detail and not ok else ""))
    if not ok:
        failures.append(name)


def main(base: str) -> int:
    base = base.rstrip("/")
    c = httpx.Client(timeout=20, follow_redirects=False)

    if base.startswith("https://"):
        plain = "http://" + base.removeprefix("https://")
        try:
            r = c.get(plain + "/")
            check("HTTP redirects to HTTPS", r.status_code in (301, 308) and r.headers.get("location", "").startswith("https://"),
                  f"{r.status_code} {r.headers.get('location')}")
        except httpx.HTTPError as exc:
            check("HTTP redirects to HTTPS", False, str(exc))

    r = c.get(base + "/api/health")
    check("API health", r.status_code == 200 and r.json().get("status") == "ok", r.text[:100])

    r = c.get(base + "/")
    check("Home page", r.status_code == 200, str(r.status_code))
    if base.startswith("https://"):
        check("HSTS header", "max-age" in r.headers.get("strict-transport-security", ""))
    check("CSP header", "frame-ancestors 'none'" in r.headers.get("content-security-policy", ""))
    check("No X-Powered-By", "x-powered-by" not in r.headers)

    for path in ["/exams", "/series", "/login", "/signup"]:
        r = c.get(base + path)
        check(f"Page {path}", r.status_code == 200, str(r.status_code))
    r = c.get(base + "/student")
    check("Student area redirects to login", r.status_code in (302, 307) and "/login" in r.headers.get("location", ""),
          str(r.status_code))

    r = c.get(base + "/api/v1/examinations")
    check("Public API: examinations", r.status_code == 200 and len(r.json()) > 0, str(r.status_code))
    r = c.get(base + "/api/v1/series")
    check("Public API: test series", r.status_code == 200, str(r.status_code))
    check("API: no-store and nosniff", r.headers.get("cache-control") == "no-store"
          and r.headers.get("x-content-type-options") == "nosniff")

    for path in ["/api/v1/me", "/api/v1/tests", "/api/v1/me/orders", "/api/v1/admin/users", "/api/v1/admin/sales"]:
        r = c.get(base + path)
        check(f"Login required: {path}", r.status_code == 401, str(r.status_code))

    for path in ["/docs", "/openapi.json"]:
        r = c.get(base + path)
        check(f"API docs hidden: {path}", r.status_code == 404, str(r.status_code))

    r = c.post(base + "/api/v1/payments/razorpay/webhook", content=b'{"event":"payment.captured","payload":{}}',
               headers={"content-type": "application/json", "x-razorpay-signature": "bad"})
    check("Webhook rejects a bad signature", r.status_code in (400, 503), str(r.status_code))

    r = c.post(base + "/api/v1/orders/00000000-0000-0000-0000-000000000000/simulate-payment")
    check("No simulated payments", r.status_code in (401, 404), str(r.status_code))

    print(f"\n{'All checks passed.' if not failures else f'{len(failures)} check(s) failed.'}")
    return 1 if failures else 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1]))

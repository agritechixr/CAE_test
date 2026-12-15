"""Load test: many students start the same mock test at the same moment, autosave, and submit.

Run it against a STAGING copy started in development mode (it logs in with the development
OTP that the API returns), never against the live site:

    python loadtest/exam_rush.py --base http://localhost:8001 --students 200 --test <slug>

Steps per student: sign up and log in (setup, not timed), then at the same moment:
open the test list, start the test, save answers N times, submit, open the result.
Reports latency percentiles per step and every error. Test accounts are
loadtest-<run>-<n>@example.com: remove them afterwards.
"""
import argparse
import asyncio
import random
import statistics
import time
import uuid
from collections import defaultdict

import httpx

timings: dict[str, list[float]] = defaultdict(list)
errors: dict[str, list[str]] = defaultdict(list)


async def timed(step: str, coro):
    t0 = time.perf_counter()
    try:
        r = await coro
    except httpx.HTTPError as exc:
        errors[step].append(type(exc).__name__)
        return None
    timings[step].append(time.perf_counter() - t0)
    if r.status_code >= 400:
        errors[step].append(f"{r.status_code} {r.text[:120]}")
        return None
    return r


async def make_student(base: str, run: str, n: int, sem: asyncio.Semaphore) -> httpx.AsyncClient | None:
    c = httpx.AsyncClient(base_url=base, timeout=60)
    email = f"loadtest-{run}-{n}@example.com"
    async with sem:
        r = await timed("setup: signup", c.post("/api/v1/auth/signup", json={
            "name": "Load Test Student", "email": email, "phone": f"6{run[:3].translate(str.maketrans('abcdef', '123456'))}{n:06d}",
            "password": "loadtest123"}))
        if r is None:
            return None
        r = await timed("setup: otp", c.post("/api/v1/auth/otp/request", json={"identifier": email}))
        code = r.json().get("dev_otp") if r else None
        if not code:
            errors["setup: otp"].append("no dev_otp (is the API in development mode?)")
            return None
        r = await timed("setup: login", c.post("/api/v1/auth/otp/verify", json={"identifier": email, "otp": code}))
    return c if r else None


def answer(q: dict, seq: int) -> dict:
    if q["type"] == "NAT":
        return {"question_id": q["id"], "nat_value": f"{random.uniform(0, 10):.2f}", "seq": seq, "time_spent_seconds": seq * 20}
    k = len(q["options"])
    picks = [random.randrange(k)] if q["type"] == "MCQ" else sorted(random.sample(range(k), random.randint(1, k)))
    return {"question_id": q["id"], "selected": picks, "seq": seq, "time_spent_seconds": seq * 20}


async def take_test(c: httpx.AsyncClient, slug: str, saves: int, think: float, go: asyncio.Event) -> bool:
    await go.wait()  # everyone starts together
    if not await timed("list tests", c.get("/api/v1/tests")):
        return False
    r = await timed("start test", c.post(f"/api/v1/tests/{slug}/start"))
    if r is None:
        return False
    paper = r.json()
    qs = paper["questions"]
    for seq in range(1, saves + 1):
        await asyncio.sleep(random.uniform(0, think))
        batch = [answer(q, seq) for q in random.sample(qs, min(3, len(qs)))]
        if not await timed("autosave", c.put(f"/api/v1/attempts/{paper['attempt_id']}/answers", json={"answers": batch})):
            return False
    final = [answer(q, saves + 1) for q in qs]
    if not await timed("submit", c.post(f"/api/v1/attempts/{paper['attempt_id']}/submit", json={"answers": final})):
        return False
    return bool(await timed("result", c.get(f"/api/v1/attempts/{paper['attempt_id']}/result")))


def pct(values: list[float], p: float) -> float:
    values = sorted(values)
    return values[min(len(values) - 1, int(round(p / 100 * (len(values) - 1))))]


async def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://localhost:8001")
    ap.add_argument("--test", required=True, help="slug of a published test every student can take (a free test)")
    ap.add_argument("--students", type=int, default=100)
    ap.add_argument("--saves", type=int, default=5, help="autosaves per student")
    ap.add_argument("--think", type=float, default=2.0, help="max seconds between autosaves")
    args = ap.parse_args()

    run = uuid.uuid4().hex[:6]
    sem = asyncio.Semaphore(20)
    print(f"Setting up {args.students} students (run {run})…")
    clients = [c for c in await asyncio.gather(*(make_student(args.base, run, i, sem) for i in range(args.students))) if c]
    print(f"{len(clients)} logged in. Starting the exam rush…")

    go = asyncio.Event()
    tasks = [asyncio.create_task(take_test(c, args.test, args.saves, args.think, go)) for c in clients]
    t0 = time.perf_counter()
    go.set()
    done = await asyncio.gather(*tasks)
    wall = time.perf_counter() - t0
    for c in clients:
        await c.aclose()

    requests = sum(len(v) for k, v in timings.items() if not k.startswith("setup"))
    print(f"\n{sum(done)}/{len(clients)} students finished the test in {wall:.1f}s "
          f"({requests} requests, {requests / wall:.0f} req/s)\n")
    print(f"{'step':<16}{'count':>7}{'p50 ms':>9}{'p95 ms':>9}{'p99 ms':>9}{'max ms':>9}{'errors':>8}")
    for step in sorted(timings, key=lambda s: (s.startswith("setup"), s)):
        v = timings[step]
        print(f"{step:<16}{len(v):>7}{statistics.median(v) * 1000:>9.0f}{pct(v, 95) * 1000:>9.0f}"
              f"{pct(v, 99) * 1000:>9.0f}{max(v) * 1000:>9.0f}{len(errors.get(step, [])):>8}")
    for step, errs in errors.items():
        print(f"\nErrors in {step} ({len(errs)}):")
        for e in sorted(set(errs))[:5]:
            print("  ", e, f"×{errs.count(e)}")


if __name__ == "__main__":
    asyncio.run(main())

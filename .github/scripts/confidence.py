"""Turn the CI results into a confidence score (0-100) for a change, and a short Markdown report.

    python confidence.py <results-dir> <base-ref> > report.md

The score is a checklist, not a probability:
  backend tests passing        35  (share of tests that passed)
  website type check           10
  website build                15
  smoke test of main pages     20  (share of pages that opened)
  backend test coverage        10  (coverage % of 100)
  size and risk of the change  10  (big changes and payment, login or database changes take points off)
Any failed test, type check, build or page caps the score at 49 ("do not merge").
"""
import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

res = Path(sys.argv[1])
base = sys.argv[2] if len(sys.argv) > 2 else ""


def read(name: str, default: str = "") -> str:
    f = res / name
    return f.read_text().strip() if f.exists() else default


# backend tests (JUnit XML from pytest)
tests = failed = 0
if (res / "junit.xml").exists():
    root = ET.parse(res / "junit.xml").getroot()
    for suite in ([root] if root.tag == "testsuite" else root.iter("testsuite")):
        tests += int(suite.get("tests", 0)) - int(suite.get("skipped", 0))
        failed += int(suite.get("failures", 0)) + int(suite.get("errors", 0))
passed = tests - failed
coverage = 0.0
if (res / "coverage.json").exists():
    coverage = json.loads((res / "coverage.json").read_text())["totals"]["percent_covered"]
typecheck = read("typecheck") == "ok"
build = read("build") == "ok"
smoke_ok, smoke_bad = (int(x) for x in (read("smoke", "0 1").split() + ["0", "0"])[:2])
smoke_total = smoke_ok + smoke_bad

# size and risk of the change
changed: list[tuple[int, str]] = []
if base:
    out = subprocess.run(["git", "diff", "--numstat", f"{base}...HEAD"], capture_output=True, text=True).stdout
    for line in out.splitlines():
        a, d, path = line.split("\t", 2)
        changed.append(((int(a) if a.isdigit() else 0) + (int(d) if d.isdigit() else 0), path))
lines = sum(n for n, _ in changed)
RISKY = {"backend/migrations/": "database migration", "backend/app/commerce/": "payments",
         "backend/app/auth/": "login and accounts", "backend/app/models/": "database models",
         "frontend/proxy.ts": "site-wide request handling", "frontend/next.config": "site configuration"}
risky = sorted({label for _, p in changed for prefix, label in RISKY.items() if p.startswith(prefix)})
risk = 10 - (6 if lines > 1500 else 3 if lines > 500 else 0) - min(4, 2 * len(risky))

parts = [
    ("Backend tests", 35 * passed / tests if tests else 0, 35, f"{passed} of {tests} passed"),
    ("Website type check", 10 if typecheck else 0, 10, "passed" if typecheck else "FAILED"),
    ("Website build", 15 if build else 0, 15, "passed" if build else "FAILED"),
    ("Main pages open (smoke test)", 20 * smoke_ok / smoke_total if smoke_total else 0, 20, f"{smoke_ok} of {smoke_total} opened"),
    ("Backend test coverage", 10 * coverage / 100, 10, f"{coverage:.0f}% of the code is run by tests"),
    ("Size and risk of the change", max(0, risk), 10,
     f"{lines} lines in {len(changed)} files" + (f"; touches {', '.join(risky)}" if risky else "")),
]
score = round(sum(p[1] for p in parts))
hard_fail = failed > 0 or tests == 0 or not typecheck or not build or smoke_bad > 0
if hard_fail:
    score = min(score, 49)
verdict = ("Do not merge: something failed" if hard_fail else
           "High: safe to merge" if score >= 90 else
           "Good: look over the risky parts, then merge" if score >= 75 else
           "Low: check carefully before merging")

print(f"## Confidence: {score}/100 · {verdict}\n")
print("| Check | Points | Result |\n| --- | --- | --- |")
for name, got, out_of, note in parts:
    print(f"| {name} | {got:.0f} / {out_of} | {note} |")
print("\nThe score is a checklist (see `.github/scripts/confidence.py`), not a promise that nothing can go wrong.")
(res / "score").write_text(f"{score}\n{verdict}\n")

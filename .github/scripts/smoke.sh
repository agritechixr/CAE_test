#!/usr/bin/env bash
# Smoke test for CI: start the backend on a fresh SQLite database and the built website, then open the main pages.
# Every page must answer 200 (after following any redirect); a 500 or no answer fails the run. Never uses the live database.
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
WORK="$(mktemp -d)"
API_PORT=18000 WEB_PORT=13000
export DATABASE_URL="sqlite:///$WORK/ci.db" ENVIRONMENT=development PAYMENTS_PROVIDER=fake DOCUMENTS_STORAGE=local \
       RATE_LIMITS=false USERS_CSV_PATH="$WORK/users.csv" GDRIVE_FOLDER_ID=""
PY="${PYTHON:-python}"

cd "$ROOT/backend"
"$PY" -m tools.ci_seed_db || exit 1
"$PY" -m uvicorn app.main:app --port $API_PORT > "$WORK/api.log" 2>&1 &
API_PID=$!
cd "$ROOT/frontend"
API_INTERNAL_URL="http://127.0.0.1:$API_PORT" NEXT_PUBLIC_API_URL="http://127.0.0.1:$API_PORT" \
  npx next start -p $WEB_PORT > "$WORK/web.log" 2>&1 &
WEB_PID=$!
trap 'kill $API_PID $WEB_PID 2>/dev/null' EXIT

for i in $(seq 1 60); do
  curl -fs -o /dev/null "http://127.0.0.1:$API_PORT/api/health" && curl -s -o /dev/null "http://127.0.0.1:$WEB_PORT/" && break
  sleep 1
done

PAGES=(/ /exams /syllabus /mock-tests /mock-tests/GATE_AG /syllabus/GATE_AG /mock-tests/ICAR_T3_T4 /syllabus/ICAR_T3_T4
       /exams/GATE_AG /series /demo /try /pyq /daily-quiz /current-affairs /current-affairs/daily /current-affairs/weekly /current-affairs/monthly /papers /guides /notices /help /help/hi /about /contact
       /login /signup /privacy /terms /sitemap.xml /robots.txt)
fail=0 passed=0
for p in "${PAGES[@]}"; do
  code=$(curl -sL -o /dev/null -w '%{http_code}' --max-time 30 "http://127.0.0.1:$WEB_PORT$p")  # after any redirect
  if [ "$code" = 200 ]; then passed=$((passed+1)); echo "ok   $code $p"
  else fail=$((fail+1)); echo "FAIL $code $p"; fi
done
for p in /api/health /api/v1/examinations /api/v1/catalog/tests; do
  code=$(curl -s -o /dev/null -w '%{http_code}' --max-time 30 "http://127.0.0.1:$API_PORT$p")
  if [ "$code" = 200 ]; then passed=$((passed+1)); echo "ok   $code $p"; else fail=$((fail+1)); echo "FAIL $code $p"; fi
done
echo "smoke: $passed passed, $fail failed"
[ -n "${SMOKE_RESULT:-}" ] && echo "$passed $fail" > "$SMOKE_RESULT"
if [ $fail -gt 0 ]; then echo "--- backend log"; tail -40 "$WORK/api.log"; echo "--- website log"; tail -40 "$WORK/web.log"; exit 1; fi

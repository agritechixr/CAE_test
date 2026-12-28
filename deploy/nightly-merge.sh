#!/bin/bash
# Nightly release (01:00 IST): the day's work on `develop` goes to `main` through one pull request, then the
# live site is deployed. During the day nothing is merged into main and nothing waits for GitHub's checks.
#
#   1. Nothing new on develop: stop.
#   2. Open (or reuse) the pull request develop -> main and wait for the checks workflow (up to 45 minutes).
#   3. Checks passed and the confidence score is at least MIN_SCORE: merge it (a merge commit, so develop and main
#      stay one history; develop is kept). Otherwise leave the pull request open and stop: nothing is deployed.
#      Before merging, wait until no student is in the middle of a test (up to 3 hours). Still busy: the pull request
#      stays open and goes out the next night. Checked once more just before the site is built and restarted.
#   4. Deploy main: install new dependencies, back up the database and run migrations if there are new ones, build
#      the website, restart the backend and the website together, check /api/health.
#   5. Leave the checkout on develop, level with main, for the next day.
#
# Installed by deploy/install-nightly.sh as ~/agriengg-server/nightly-merge.sh (a copy, so switching branches
# cannot change the running script) and run by the LaunchAgent com.agriengg.nightly. Log:
# ~/agriengg-server/logs/nightly.log. No secrets in here: the database address is read from the backend's
# LaunchAgent, as the other jobs do.
#
# `nightly-merge.sh --busy` only prints how many students are in a test now (use it before a deploy by hand).
set -uo pipefail
export PATH=/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin

REPO=/Users/raunak/Desktop/exam
MIN_SCORE=75
WAIT_MINUTES=45
BACKUPS=$HOME/agriengg-server/backups
BUSY_WAIT_MINUTES=180    # before merging
RECHECK_WAIT_MINUTES=30  # before the restart, when the merge is already done

log() { echo "$(date '+%Y-%m-%d %H:%M:%S') $*"; }
fail() { log "STOPPED: $*"; exit 1; }

DBURL=$(/usr/libexec/PlistBuddy -c "Print :EnvironmentVariables:DATABASE_URL" \
  "$HOME/Library/LaunchAgents/com.agriengg.backend.plist" 2>/dev/null)

# Students in the middle of a test: worked on it in the last 15 minutes, not paused, time not over. Reads only.
busy() {
  PGCONNECT_TIMEOUT=10 PGOPTIONS='-c default_transaction_read_only=on' psql "${DBURL/+psycopg/}" -w -At -c \
    "select count(*) from attempts where status = 'in_progress' and paused_at is null and deadline_at > now()
     and coalesce(last_activity_at, started_at) > now() - interval '15 minutes'" 2>/dev/null
}

# Wait up to $1 minutes for nobody to be in a test. 0: nobody. 1: still busy. 2: the database could not be read.
wait_for_students() {
  local n said= end=$(( $(date +%s) + $1 * 60 ))
  while :; do
    n=$(busy) || return 2
    [[ "$n" =~ ^[0-9]+$ ]] || return 2
    [ "$n" -eq 0 ] && return 0
    [ -n "$said" ] || log "$n student(s) in a test: waiting up to $1 minutes"
    said=1
    [ "$(date +%s)" -lt "$end" ] || return 1
    sleep "${BUSY_POLL_SECONDS:-60}"
  done
}

if [ "${1:-}" = --busy ]; then
  busy || { echo "could not read the database" >&2; exit 1; }
  exit 0
fi

cd "$REPO" || fail "no checkout at $REPO"
git rev-parse --git-dir >/dev/null 2>&1 \
  || fail "macOS does not let this job read $REPO: give /bin/bash Full Disk Access in System Settings"
if ! git diff --quiet || ! git diff --cached --quiet; then
  fail "the checkout has uncommitted changes to tracked files: commit them to develop first"
fi
git fetch -q origin || fail "git fetch failed"
new=$(git rev-list --count origin/main..origin/develop)
if [ "$new" -eq 0 ]; then log "nothing new on develop"; exit 0; fi
log "$new new commit(s) on develop"

pr=$(gh pr list --base main --head develop --state open --json number --jq '.[0].number // empty')
if [ -z "$pr" ]; then
  day=$(TZ=Asia/Kolkata date -v-1d +%Y-%m-%d)
  body=$(printf 'The day'"'"'s changes on develop (%s):\n\n%s\n\nMerged automatically at 01:00 when the checks pass with a confidence of %s or more.\n\n🤖 Generated with [Claude Code](https://claude.com/claude-code)' \
    "$day" "$(git log --no-merges --format='- %s' origin/main..origin/develop | head -40)" "$MIN_SCORE")
  gh pr create --base main --head develop --title "Daily release $day" --body "$body" >/dev/null \
    || fail "could not open the pull request"
  pr=$(gh pr list --base main --head develop --state open --json number --jq '.[0].number // empty')
fi
[ -n "$pr" ] || fail "no pull request"
log "pull request #$pr: waiting for the checks"

sleep 30
state=pending
for _ in $(seq 1 $((WAIT_MINUTES * 2))); do
  buckets=$(gh pr checks "$pr" --json bucket --jq '[.[].bucket] | unique | join(",")' 2>/dev/null || echo pending)
  case "$buckets" in
    *fail*|*cancel*) state=fail; break ;;
    pass|pass,skipping|skipping,pass) state=pass; break ;;
  esac
  sleep 30
done
[ "$state" = pass ] || fail "checks did not pass ($state): pull request #$pr left open, nothing deployed"

score=$(gh pr view "$pr" --json comments \
  --jq '[.comments[] | select(.body | startswith("<!-- confidence-report -->"))][-1].body // ""' \
  | sed -n 's/.*Confidence: \([0-9][0-9]*\)\/100.*/\1/p' | head -1)
[ -n "$score" ] || fail "no confidence score on #$pr: left open"
[ "$score" -ge "$MIN_SCORE" ] || fail "confidence $score is below $MIN_SCORE: #$pr left open, nothing deployed"
log "checks passed, confidence $score/100"

wait_for_students "$BUSY_WAIT_MINUTES"
case $? in
  1) fail "students are still in a test: #$pr left open for the next night, nothing deployed" ;;
  2) fail "could not check for students in a test: #$pr left open, nothing deployed" ;;
esac
log "nobody is in a test: merging #$pr"

before=$(git rev-parse origin/main)
gh pr merge "$pr" --merge || fail "merge of #$pr failed"
git fetch -q origin
git checkout -q main && git merge -q --ff-only origin/main || fail "could not update main locally"
changed=$(git diff --name-only "$before" HEAD)

if echo "$changed" | grep -q '^backend/requirements'; then
  (cd backend && .venv/bin/pip install -q -r requirements.txt) || fail "pip install failed"
fi
if echo "$changed" | grep -q '^frontend/package-lock.json'; then
  (cd frontend && npm ci --no-audit --no-fund) || fail "npm ci failed"
fi

# Merged already, so this only picks a quiet moment; answers are kept on the student's device through a restart.
wait_for_students "$RECHECK_WAIT_MINUTES" || log "note: deploying although a student may be in a test"
if echo "$changed" | grep -q '^backend/migrations/versions/'; then
  stamp=$(date +%Y%m%d_%H%M)
  pg_dump -Fc "${DBURL/+psycopg/}" -f "$BACKUPS/before_migration_$stamp.dump" || fail "backup before migration failed"
  (cd backend && DATABASE_URL="$DBURL" .venv/bin/alembic upgrade head) || fail "migration failed (backup: before_migration_$stamp.dump)"
  log "migrations applied (backup before_migration_$stamp.dump)"
fi
if echo "$changed" | grep -q '^frontend/'; then
  (cd frontend && npm run build >/dev/null 2>&1) || fail "website build failed: nothing was restarted"
  launchctl kickstart -k "gui/$(id -u)/com.agriengg.frontend"
fi
launchctl kickstart -k "gui/$(id -u)/com.agriengg.backend"
sleep 10
code=$(curl -s -o /dev/null -w '%{http_code}' https://agriengg-tests.in/api/health)
log "deployed main $(git rev-parse --short HEAD); health $code"

git checkout -q develop && git merge -q --ff-only origin/main && git push -q origin develop \
  || log "note: develop could not be moved level with main"
log "done"

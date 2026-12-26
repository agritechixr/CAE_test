#!/bin/bash
# Nightly release (01:00 IST): the day's work on `develop` goes to `main` through one pull request, then the
# live site is deployed. During the day nothing is merged into main and nothing waits for GitHub's checks.
#
#   1. Nothing new on develop: stop.
#   2. Open (or reuse) the pull request develop -> main and wait for the checks workflow (up to 45 minutes).
#   3. Checks passed and the confidence score is at least MIN_SCORE: merge it (a merge commit, so develop and main
#      stay one history; develop is kept). Otherwise leave the pull request open and stop: nothing is deployed.
#   4. Deploy main: back up the database and run migrations if there are new ones, install new dependencies, build
#      the website, restart the backend and the website, check /api/health.
#   5. Leave the checkout on develop, level with main, for the next day.
#
# Installed by deploy/install-nightly.sh as ~/agriengg-server/nightly-merge.sh (a copy, so switching branches
# cannot change the running script) and run by the LaunchAgent com.agriengg.nightly. Log:
# ~/agriengg-server/logs/nightly.log. No secrets in here: the database address is read from the backend's
# LaunchAgent, as the other jobs do.
set -uo pipefail
export PATH=/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin

REPO=/Users/raunak/Desktop/exam
MIN_SCORE=75
WAIT_MINUTES=45
BACKUPS=$HOME/agriengg-server/backups

log() { echo "$(date '+%Y-%m-%d %H:%M:%S') $*"; }
fail() { log "STOPPED: $*"; exit 1; }

cd "$REPO" || fail "no checkout at $REPO"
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
log "checks passed, confidence $score/100: merging #$pr"

before=$(git rev-parse origin/main)
gh pr merge "$pr" --merge || fail "merge of #$pr failed"
git fetch -q origin
git checkout -q main && git merge -q --ff-only origin/main || fail "could not update main locally"
changed=$(git diff --name-only "$before" HEAD)

DBURL=$(/usr/libexec/PlistBuddy -c "Print :EnvironmentVariables:DATABASE_URL" \
  "$HOME/Library/LaunchAgents/com.agriengg.backend.plist" 2>/dev/null)
if echo "$changed" | grep -q '^backend/migrations/versions/'; then
  stamp=$(date +%Y%m%d_%H%M)
  pg_dump -Fc "${DBURL/+psycopg/}" -f "$BACKUPS/before_migration_$stamp.dump" || fail "backup before migration failed"
  (cd backend && DATABASE_URL="$DBURL" .venv/bin/alembic upgrade head) || fail "migration failed (backup: before_migration_$stamp.dump)"
  log "migrations applied (backup before_migration_$stamp.dump)"
fi
if echo "$changed" | grep -q '^backend/requirements'; then
  (cd backend && .venv/bin/pip install -q -r requirements.txt) || fail "pip install failed"
fi
if echo "$changed" | grep -q '^frontend/package-lock.json'; then
  (cd frontend && npm ci --no-audit --no-fund) || fail "npm ci failed"
fi

launchctl kickstart -k "gui/$(id -u)/com.agriengg.backend"
if echo "$changed" | grep -q '^frontend/'; then
  (cd frontend && npm run build >/dev/null 2>&1) || fail "website build failed: the site still serves the old build"
  launchctl kickstart -k "gui/$(id -u)/com.agriengg.frontend"
fi
sleep 10
code=$(curl -s -o /dev/null -w '%{http_code}' https://agriengg-tests.in/api/health)
log "deployed main $(git rev-parse --short HEAD); health $code"

git checkout -q develop && git merge -q --ff-only origin/main && git push -q origin develop \
  || log "note: develop could not be moved level with main"
log "done"

# Notes for AI coding assistants

Read this first in every session. Architecture: [ARCHITECTURE.md](ARCHITECTURE.md).

## The project

Mock-test website for Agricultural Engineering exams, live at https://agriengg-tests.in.
Next.js 16 in `frontend/`, FastAPI in `backend/`, PostgreSQL 16 on `localhost:55432` (database `agri`).
The live site runs from this machine through macOS LaunchAgents and a Cloudflare tunnel.

## Commands

```bash
# Backend tests: always unset DATABASE_URL so tests use a temporary sqlite database, never the live one
cd backend && env -u DATABASE_URL .venv/bin/python -m pytest -q

# Frontend type check
cd frontend && npx tsc --noEmit -p .

# Smoke test as in CI (fresh SQLite database, ports 18000 and 13000; needs a website build first)
PYTHON=backend/.venv/bin/python env -u DATABASE_URL bash .github/scripts/smoke.sh

# Check the whole website: pages, links, menus (live, look only); login, a test, admin pages (private copy)
# Also runs by itself every Saturday at 06:30 and emails the report (deploy/install-sitecheck.sh)
cd backend && .venv/bin/python -m tools.sitecheck

# Before a deploy by hand: how many students are in a test now (wait for 0)
bash deploy/nightly-merge.sh --busy

# Deploy the website: always restart after a build, or the live site serves pages without CSS
cd frontend && npm run build && launchctl kickstart -k gui/$(id -u)/com.agriengg.frontend

# Deploy the backend
launchctl kickstart -k gui/$(id -u)/com.agriengg.backend

# Check
curl -s -o /dev/null -w '%{http_code}\n' https://agriengg-tests.in/api/health
```

## Rules

1. **Work on `develop`; it goes to `main` once a day, at 01:00.** Never commit straight to `main`, and do not open
   pull requests to `main` during the day (each one waits several minutes for the checks).
   - `git checkout develop && git pull`. Commit there, or on a feature branch (`git checkout -b fix/login-text
     develop`) merged back into `develop` locally. `git push origin develop`.
   - Before each commit run the backend tests and the website type check locally (commands above).
   - Log every change in `TRACKER.md`: a new `### YYYY-MM-DD — title` entry with bullets, right after `## Change log`.
   - At 01:00 the LaunchAgent `com.agriengg.nightly` runs `deploy/nightly-merge.sh` (installed by
     `deploy/install-nightly.sh`): it opens one pull request `develop` -> `main`, waits for the **checks** workflow
     (backend tests, type check, build, smoke test, **confidence score**), merges it when the checks pass with a
     score of 75 or more, then deploys (migrations with a backup first, build, restarts) and leaves `develop` level
     with `main`. The merge publishes a GitHub release with the score; GitHub emails it. Log:
     `~/agriengg-server/logs/nightly.log`. A failed check leaves the pull request open and deploys nothing.
   - So changes reach the live site the next night. Database content work (question loads, test schedules) is
     not code and is not held by this; it follows rule 11.
   - Urgent fix only when the owner asks: a pull request from `develop` to `main` by hand, merged with
     `gh pr merge --merge` after the checks pass, then the deploy commands above.
2. **Never commit private material:** `paper/`, `books/`, `backend/data/`, `private_documents/`,
   `backups/`, any `.env` file, OAuth tokens, keys, LaunchAgent files. The repository is public.
   Before each commit, check the staged file list and the added lines for secrets, personal emails and
   phone numbers.
3. **Back up the database before changing content** (question loads, test rebuilds, tagging, migrations):
   `pg_dump -Fc` into the backups folder outside the repository.
4. **Questions come only from study material the owner supplies.** Write them in our own words, with no
   book title, author, university or brand in questions, the tracker or commits. If there is no
   material for a topic, report the gap; do not write questions from general knowledge.
5. **Official previous-year questions** keep their original stems and options.
6. **Tests that students have attempted are frozen:** never change their questions.
7. **Never run tests or destructive scripts against the live database.** Test accounts use
   `@example.com` addresses. Never delete real user accounts or the OAuth token files.
8. **Copyright:** news and research items are a headline or citation, a link and our own summary only.
   Never fabricate reviews, testimonials or citations.
9. **Secrets** stay where they are (`backend/.env`, `backend/data/`, LaunchAgent files). Never print
   them, copy them into code, or send them to outside services.
10. Stop only processes you started.
11. **Monthly release: new questions and tests reach students only on the 1st of each month, 10:00 IST.**
    Between releases the questions and the number of tests do not change (`app/release.py`).
    - Load new questions as drafts: `set_loader` **without** `--publish`. Nobody sees them.
    - Before the 1st, publish that month's batch and build its tests with `release_at = next_release()`
      (scheduled, so nothing opens early). Previous-year questions show on the PYQ pages as soon as they are
      published: publish those on the 1st itself.
    - Full mocks: **+2 of each paper per exam per release** when the new questions are enough for full papers by
      the syllabus, otherwise +1. An exam with a known date gets its mocks on the releases before it.
    - No release on 1 January 2027: its tests opened early, on 27 December 2026. The next release is 1 February 2027
     (`SKIPPED` in `app/release.py`).
   - Chapter tests have **30 questions**; only a chapter's last test may be shorter. All of them were remade to this
     size once, with the owner's approval (`app/mocktests/rechapter.py`); tests students had opened were kept.
   - Published tests are never changed; only a reported wrong answer or typo is fixed at once.
    - `python -m app.mocktests.chapter_release` publishes drafts into chapter tests of 30 (plan, build, check, open,
      undo; `--hold FILE` keeps doubtful questions as drafts).
    - `python -m app.release` shows what opens at each release and the drafts waiting; `spread` moves scheduled
      full mocks onto the 1sts.

## Where things are

| Need | Look in |
| --- | --- |
| Pages | `frontend/app/` |
| Shared UI | `frontend/components/` |
| API client | `frontend/lib/` |
| API routes | `backend/app/api/v1/` |
| Database models | `backend/app/models/` |
| Migrations | `backend/migrations/` |
| User accounts (CSV) | `backend/app/auth/csv_store.py` |
| Settings | `backend/app/core/` |
| Watchdog, backups | `backend/app/watchdog.py`, `backend/app/offsite_backup.py` |
| Change history | `TRACKER.md` |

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

# Deploy the website: always restart after a build, or the live site serves pages without CSS
cd frontend && npm run build && launchctl kickstart -k gui/$(id -u)/com.agriengg.frontend

# Deploy the backend
launchctl kickstart -k gui/$(id -u)/com.agriengg.backend

# Check
curl -s -o /dev/null -w '%{http_code}\n' https://agriengg-tests.in/api/health
```

## Rules

1. **Work on a branch, merge through a pull request.** Never commit straight to `main`.
   - `git checkout main && git pull`, then `git checkout -b <short-name>` (for example `fix/login-text`).
   - Log every change in `TRACKER.md`: a new `### YYYY-MM-DD — title` entry with bullets, right after `## Change log`.
   - Commit, `git push -u origin <branch>`, then `gh pr create --base main --fill`.
   - The **checks** workflow (`.github/workflows/checks.yml`) runs the backend tests, the website type check and
     build, and a smoke test of the main pages, and comments a **confidence score** on the pull request.
   - Merge only when the checks pass and the score is 75 or more: `gh pr merge --squash --delete-branch`.
     The merge into `main` runs the checks again and publishes a GitHub release with the score; GitHub emails it.
   - Then deploy from `main`: `git checkout main && git pull`, then the deploy commands above.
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
    - Published tests are never changed; only a reported wrong answer or typo is fixed at once.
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

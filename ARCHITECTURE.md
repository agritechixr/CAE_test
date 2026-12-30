# Architecture

One page on how the site fits together. Details: [docs/database.md](docs/database.md),
[docs/deployment.md](docs/deployment.md), change history in [TRACKER.md](TRACKER.md).

## The big picture

```
Student's browser
      │  https://agriengg-tests.in
      ▼
Cloudflare tunnel ──▶ Next.js website (port 3000)
                          │  /api/*  (proxied by frontend/app/api/[...path])
                          ▼
                      FastAPI backend (port 8000) ──▶ PostgreSQL 16 (port 55432)
                          │                         ──▶ backend/data/ (users, documents, media, tokens)
                          ├──▶ Gmail SMTP (OTP codes, notices, alerts)
                          ├──▶ Google Drive (documents, off-site backups)
                          └──▶ Telegram bot (posts to the public channel)
```

Today everything runs on one Mac, started by macOS LaunchAgents (`com.agriengg.*`), with a Cloudflare
tunnel giving it the public address. [docs/deployment.md](docs/deployment.md) describes the alternative:
one Linux server with Docker and Caddy (`docker-compose.prod.yml`, `deploy/`).

## Parts

| Part | Folder | What it does |
| --- | --- | --- |
| Website | `frontend/` | Next.js 16 (App Router, TypeScript). Pages in `frontend/app/`, shared pieces in `frontend/components/`, API client and helpers in `frontend/lib/`. Most public pages are rendered on the server so search engines can read them. |
| API | `backend/app/api/v1/` | FastAPI routes: catalog and exams, student tests, practice, payments, admin, owner, news, notices. |
| Business logic | `backend/app/` | `auth/` (accounts, OTP, sessions), `questions/`, `mocktests/` (building tests from the bank), `evaluation/` (scoring), `commerce/` (packs, prices, coupons, UPI/Razorpay), `notices/`, `news/`, `research/`, `push/` (browser notifications). |
| Database | PostgreSQL | Question bank, tests, attempts, payments, notices. Schema changes are Alembic migrations. |
| User accounts | `backend/data/users.csv` | Accounts live in a CSV store (`app/auth/csv_store.py`), not in PostgreSQL. Never committed. |
| Files | `backend/data/` | Documents, media, OAuth tokens, keys and state files. Never committed. |

## How content flows

1. **Question bank.** Questions (stem, options, solution, subject/topic tags, source) are written from
   supplied study material and loaded into PostgreSQL. Every edit bumps the question's version and keeps
   a revision, so changes can be traced and undone.
2. **Tests.** Mock tests are built from the bank in each exam's own pattern (sections, marks, negative
   marking, time). A test keeps its own copy of each question; once a student has attempted a test,
   its questions are frozen.
3. **Exams → papers → syllabus / tests.** The site is organised by exam (GATE AG, ICAR PG, ICAR T-3/T-4,
   state AE exams, CWC). Each exam has papers, and each paper has its syllabus, previous-year papers and
   mock tests.
4. **Taking a test.** Full screen, timed per section, answers saved as the student goes. Scoring and
   the result analysis run on the backend.
5. **Paid packs.** A student buys a pack; access is granted only after the payment is verified on the
   server.
6. **Notices, news and research.** A daily job fetches exam notices and agriculture news; nothing is
   shown until an admin approves it.

## Roles

- **Student:** signs up with email and OTP, takes tests, sees results, saves "Your paper".
- **Tester:** any account an admin marks as tester (Admin → Students → Accounts → Make tester). Opens every test free to check
  it as students see it; no admin pages. Counted in visitor and sales figures like any student.
- **Admin:** edits questions and tests, approves notices, handles reported questions, manages coupons.
- **Owner:** a separate dashboard for visitors and revenue.

## Scheduled jobs (LaunchAgents)

| Job | When | What |
| --- | --- | --- |
| backup | 03:00 daily | `pg_dump` + data folder, kept 14 days locally, encrypted copy to Google Drive |
| watchdog | every 5 min | `app.watchdog`: checks site, API and tunnel; restarts once; emails if still down, disk low or backup failing |
| notices | 07:30 daily | `app.notices.fetch`: exam notices, news, research papers (wait for approval) |
| promo | 10:00 and 21:00 | `app.telegram promo`: free-test poster (different exam each time); at 10:00 also today's free GATE AG mock; Sunday night the week's top scorers |
| telegram, push, summary, weekly | scheduled | channel posts, browser notifications, daily summary and weekly emails |

Outside check: `.github/workflows/uptime.yml` opens the site every 15 minutes, so GitHub emails the owner
if the whole machine is off.

## Security, in short

- Secrets (SMTP password, payment keys, bot token, OAuth files) live only in `backend/.env`,
  `backend/data/` and the LaunchAgent files, never in this repository.
- Logins use OTP codes and server-side sessions; admin and owner routes check the role on every request.
- Paid content is checked on the server; the browser is never trusted for access.
- The question bank, papers and study material are private and not in this repository.

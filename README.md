# Agricultural Engineering Mock Test Platform

Mock tests for Agricultural Engineering competitive examinations in India:
general exams (GATE AG, ICAR PG, and UPSC once the target exam is confirmed)
and State AE exams (BPSC, RPSC, UPPSC, with more states added as data). One configurable platform: exam patterns,
marking schemes and syllabus are data, not code.

**Stack:** Next.js 15 (TypeScript) · FastAPI · SQLAlchemy 2 · Alembic · PostgreSQL 16 · Docker

## Quick start (Docker)

```bash
docker compose up --build
docker compose exec backend python -m app.seed.run   # load exams, marking schemes, syllabus
```

- Web: http://localhost:3000/exams
- API docs: http://localhost:8000/docs

## Local development without Docker

```bash
# backend (needs a PostgreSQL database; see backend/.env.example)
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
alembic upgrade head
python -m app.seed.run
uvicorn app.main:app --reload
pytest

# frontend
cd frontend
npm install
npm run dev
```

## Accounts and login

- Sign up at `/signup` (name, email, mobile, password); log in at `/login` with email or mobile and an OTP.
- Forgot password at `/forgot-password` (OTP to the registered email or mobile).
- Student portal: `/student` (dashboard), `/student/exams` (choose examinations), `/student/profile`
  (name, verify/change email and mobile, change password).
- Admin: `/admin` (search users, disable/enable, change role). Make the first admin from `backend/`:
  `python -m app.auth.manage make-admin you@example.com` (also `make-student`, `list`).
- Accounts are stored in `backend/data/users.csv` (password hashes only); admin and security actions go to
  `backend/data/audit_log.csv`. Both files are git-ignored: back them up separately.
- In development the OTP is printed in the backend log and shown on the login page. Production needs
  `ENVIRONMENT=production`, a random `SECRET_KEY` and a real SMS/email OTP sender.

## Layout

```
backend/
  app/
    api/v1/        HTTP routes: catalogue, auth, me (profile), admin
    auth/          CSV user store, OTP service, password hashing, sessions
    core/          settings, database session
    models/        SQLAlchemy models — the schema (see docs/database.md)
    schemas/       Pydantic request/response models
    evaluation/    scoring engine for MCQ / MSQ / NAT, driven by marking-scheme rules
    seed/          examinations, patterns, marking schemes, syllabus (idempotent)
  migrations/      Alembic migrations
  tests/
frontend/
  app/             Next.js App Router pages
  lib/api.ts       typed API client (server side)
  lib/auth.ts      auth calls from the browser
  middleware.ts    sends logged-out visitors from /student and /admin to /login
  app/api/         proxy from the website to the API
question_bank/     source question files per exam (for importers, Week 3)
docs/              database design, wireframes
```

## Roadmap status

- [x] **Week 1 – Foundation:** schema for all modules, FastAPI + Next.js,
  PostgreSQL + Docker, seeded exams/subjects/topics, scoring engine, wireframes
- [x] **Week 2 – Authentication and student portal:** signup, OTP login, forgot password,
  email/mobile verification, profile, dashboard, exam selection, student/admin roles
- [ ] Week 3 – Question management
- [ ] Weeks 4–5 – Mock test engine
- [ ] Week 6 – Results and analytics
- [ ] Week 7 – Payments (Razorpay) and test series
- [ ] Week 8 – Deployment and testing

## Before selling tests

The seeded exam patterns are marked **unverified**. Check each one against the
latest official notification, correct it and set `is_verified`.
Patterns for the State AE exams (BPSC, RPSC, UPPSC) still need to be added. The UPSC entry is
inactive because UPSC Engineering Services has no Agricultural Engineering
stream; decide which UPSC exam (if any) to target.

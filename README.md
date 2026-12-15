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

## Question bank (admin)

- `/admin/questions`: search and filter questions, create and edit MCQ / MSQ / NAT questions with
  equations (`$...$`) and images, then Submit → Publish (or send back with a note).
- `/admin/import`: download the template, check a CSV/Excel file, then import (all rows or none, as drafts).
  A starter file is in `question_bank/gate_ag/starter_questions.csv`.
- `/admin/catalog`: examinations, subjects, topics and subtopics. Changes made here are kept when the
  seed runs again. Uploaded images are stored in `backend/data/media/` (back it up with the CSV files).
- `/admin/documents`: private library of previous-year papers, answer keys and notes (PDF or .docx, up to
  50 MB), tagged by exam, year and paper. Files are stored in `backend/data/documents/`, or in a Google
  Drive folder (see docs/google-drive-storage.md), and only admins can open them. **Never commit papers to this public repository** (`paper/` is git-ignored).
  "Extract questions" reads a question-paper PDF, shows every question with its options, answer and
  warnings for review and editing, then creates drafts linked to the paper and page.
- Questions get readable IDs such as `AG-SWCE-0001` (or your own in the `question_id` column), can be
  imported from JSON as well as CSV/Excel, can be marked "AI-generated" (a worked solution is then needed
  to publish), and can contain Markdown tables (`| List-I | List-II |`).

## Layout

```
backend/
  app/
    api/v1/        HTTP routes: catalogue, auth, me (profile), admin, admin questions/catalogue, media
    questions/     question validation, review workflow, importer, image storage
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
question_bank/     question files to import (starter: gate_ag/starter_questions.csv)
docs/              database design, wireframes
```

## Roadmap status

- [x] **Week 1 – Foundation:** schema for all modules, FastAPI + Next.js,
  PostgreSQL + Docker, seeded exams/subjects/topics, scoring engine, wireframes
- [x] **Week 2 – Authentication and student portal:** signup, OTP login, forgot password,
  email/mobile verification, profile, dashboard, exam selection, student/admin roles
- [x] **Week 3 – Question management:** question editor (MCQ/MSQ/NAT, equations, images),
  review and publishing, CSV/Excel import, catalogue management, starter question bank
- [x] **Weeks 4–5 – Mock test engine:** tests built from the exam pattern, a subject, a topic or a
  previous-year paper; sections and marking schemes; server timer; palette, mark for review, autosave
  with offline backup; MCQ/MSQ/NAT marking with negative and partial marks; automatic submission
- [x] **Week 6 – Results and analytics:** score, sections, subjects, topics, strong/weak subjects,
  time per question, rank and estimated percentile, comparison with other students, solutions,
  progress over time
- [ ] Week 7 – Payments (Razorpay) and test series
- [ ] Week 8 – Deployment and testing

## Mock tests

- Admin, `/admin/tests`: "Build from the question bank" picks published questions tagged for the exam
  (full-length by the pattern's sections, or subject, topic, previous-year paper), or start an empty
  test and add questions by hand. Set the opening time and when answers/scores are shown, then Publish.
  Publishing freezes a copy of every question: later edits in the bank do not change the test.
- Students, `/student/tests`: instructions → Start → the exam screen (server timer, question palette,
  mark for review, autosave every 5 s, answers kept in the browser if the internet drops, automatic
  submission at zero) → result with analysis and solutions; `/student/performance` for progress.
- Only each student's first attempt at a test is ranked; later attempts are practice.

## Before selling tests

The seeded exam patterns are marked **unverified**. Check each one against the
latest official notification, correct it and set `is_verified`.
Patterns for the State AE exams (BPSC, RPSC, UPPSC) still need to be added. The UPSC entry is
inactive because UPSC Engineering Services has no Agricultural Engineering
stream; decide which UPSC exam (if any) to target.

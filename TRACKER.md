# Development Tracker

A running record of everything added or changed during development, the
decisions behind it, and what is still open. Newest entries go at the top of
the **Change log**.

## Roadmap progress

| Week | Milestone | Status | Completed |
|---|---|---|---|
| 1 | Project foundation | ✅ Done | 2026-12-15 |
| 2 | Authentication and student portal | ⏳ Next | |
| 3 | Question management | ⬜ Not started | |
| 4–5 | Mock test engine | ⬜ Not started | |
| 6 | Results and analytics | ⬜ Not started | |
| 7 | Payments and test series | ⬜ Not started | |
| 8 | Deployment and testing | ⬜ Not started | |

## Open items and decisions needed

| # | Item | Owner | Status |
|---|---|---|---|
| 1 | Decide which UPSC exam to target (ESE has no Agricultural Engineering stream). `UPSC_IES` is seeded but inactive. | Product | Open |
| 2 | Verify GATE AG and ICAR PG patterns against the latest official notifications, then set `is_verified`. | Content | Open |
| 3 | Add exam patterns for BPSC, RPSC and UPPSC from current advertisements; decide which other states to add. | Content | Open |
| 4 | Create a GitHub repository and push: https://github.com/agritechixr/CAE_test (public). | Dev | Done 2026-12-15 |
| 5 | Run `docker compose up --build` on a machine with Docker (not yet tested). | Dev | Open |
| 6 | Terms of service, privacy, refund policy, GST/business registration before launch. | Business | Open |
| 7 | Add official syllabus PDFs for ICAR PG, BPSC, RPSC and UPPSC. | Content | Open |
| 8 | Confirm Agricultural Engineering eligibility for CWC Management Trainee (Technical) in the next CWC advertisement. | Content | Open |

## Change log

### 2026-12-15 — GitHub repository

**Added**
- Remote `origin` = https://github.com/agritechixr/CAE_test.git (public); `main` pushed and tracking `origin/main`.

**Decisions**
- The repository is public: keep paid question-bank content (`question_bank/`, imports) out of it, or make the repository private before adding questions.

### 2026-12-15 — CWC Management Trainee (Technical)

**Added**
- Exam `CWC_MT_TECH` (Central Warehousing Corporation, Management Trainee (Technical)) in **General examinations**, from advertisement No. CWC/1-Manpower/DR/Rectt/2024/01 (`syllabus/cwc.pdf`). Only the Management Trainee (Technical) syllabus and pattern are used.
- Subjects: Basic Agriculture (30), Biotechnology (20), Entomology (30), Chemistry (20) with their official topics, plus General Awareness, English Language, Reasoning and Computer Aptitude, Data Analysis & Quantitative Aptitude (no official topic list).
- Pattern (marked verified, taken from the advertisement): 200 questions, 200 marks, 150 minutes in 5 separately timed sections; 1/4 negative marking; 60% minimum in Professional Knowledge.
- Advertisement PDF served at `/syllabus/CWC_2024_Advertisement.pdf` and linked at the bottom of the exam page.
- Exam page shows each section's time limit and notes subjects with no official topic list. 19 tests passing.

**Decisions**
- Added at the owner's request. Note: this advertisement lists eligibility as a PG in Agriculture (Entomology/Microbiology/Biochemistry) or Biochemistry/Zoology with Entomology; the exam description makes no eligibility claim.

### 2026-12-15 — Exam categories: General and State AE

**Added**
- `exam_categories` table and `examinations.category_id`; migration `20261215_0003_add_exam_categories.py`.
- Two categories: **General examinations** (GATE AG, ICAR PG; UPSC hidden until confirmed) and **State AE examinations** (BPSC AE – Bihar, RPSC AE – Rajasthan, UPPSC AE – Uttar Pradesh).
- New exams `RPSC_AE` and `UPPSC_AE` (Engineering subjects + General Studies; patterns to be added).
- API `GET /api/v1/exam-categories` (categories with their active exams); exam detail now includes its category.
- Examinations page grouped into the two categories; breadcrumb (Examinations › category) on each exam page.
- Tests for category grouping and exam retirement (18 tests passing).

**Removed**
- Generic `STATE_AE` examination, replaced by one exam per state. The seed now **deactivates** (never deletes) any exam dropped from the seed data, so existing tests and purchases keep their links.

**Decisions**
- A new state is added by copying a State AE entry in `backend/app/seed/data.py` and running the seed; no code change.

### 2026-12-15 — Official GATE 2026 AG syllabus

**Added**
- `syllabus_documents` table (exam, year, title, URL) and migration `20261215_0002_add_syllabus_documents.py`; returned by `GET /api/v1/examinations/{code}`.
- Official PDF served by the website at `/syllabus/GATE_AG_2026_Syllabus.pdf` (copy of `syllabus/AG_2026_Syllabus.pdf`).
- "Official syllabus" section with the PDF link at the bottom of each exam page.
- Tests for syllabus documents, topic-code uniqueness and outdated-topic cleanup (16 tests passing).

**Changed**
- GATE AG Sections 1–7 (Engineering Mathematics to Dairy and Food Engineering) now follow the official GATE 2026 syllabus (IIT Guwahati): 43 topics, 230 topic and subtopic entries in all subjects. General Aptitude kept as the common GATE section.
- Subject "Agricultural Processing Engineering" renamed to the official "Agricultural Process Engineering".
- Subtopic codes now end in a short hash of the topic and subtopic names, so long names cannot collide.
- Seed now deletes topics that are no longer in the syllabus, unless a question or mock test uses them (those are kept and reported).

**Decisions**
- Syllabus PDFs are data (`syllabus_documents`), so ICAR, BPSC and state PDFs can be added the same way.
- `syllabus/` at the repo root holds the source files; the copy in `frontend/public/syllabus/` is what the website serves.

### 2026-12-15 — Week 1: Project foundation

**Added**
- Repository layout: `backend/`, `frontend/`, `docs/`, `question_bank/`, `docker-compose.yml`, `README.md`, `.gitignore`.
- **Database schema** (27 tables) in `backend/app/models/`:
  - Users: `users`, `auth_tokens`, `user_examinations`
  - Catalogue: `examinations`, `exam_patterns`, `marking_schemes`, `subjects`, `examination_subjects`, `topics`
  - Question bank: `questions`, `question_options`, `question_examinations`, `question_media`, `question_revisions`
  - Mock tests: `mock_tests`, `mock_test_sections`, `mock_test_questions`
  - Attempts: `attempts`, `attempt_responses`
  - Commerce: `test_series`, `test_series_items`, `coupons`, `orders`, `payments`, `payment_webhook_events`, `entitlements`
  - Audit: `audit_logs`
- Alembic setup and initial migration `20261215_0001_initial_schema.py` (tested on PostgreSQL 16: upgrade, downgrade, re-upgrade).
- Scoring engine `backend/app/evaluation/scoring.py`: MCQ, MSQ (none/proportional partial) and NAT, driven by marking-scheme rules; exact fraction arithmetic.
- Idempotent seed (`python -m app.seed.run`): 5 examinations, 4 marking schemes, 11 subjects, 155 topics/subtopics, GATE AG and ICAR PG patterns (unverified).
- API: `GET /health`, `GET /api/v1/examinations`, `GET /api/v1/examinations/{code}`, `GET /api/v1/subjects`.
- Frontend (Next.js 15): home page, `/exams`, `/exams/[code]` (pattern and syllabus).
- Docker: backend and frontend Dockerfiles, Compose stack with PostgreSQL.
- Docs: `docs/database.md`, `docs/wireframes.md`.
- Tests: 14 backend tests (scoring, catalogue API, seed idempotency), all passing.

**Decisions**
- Enums stored as VARCHAR + CHECK (not native PG enums) so values can be added easily.
- Money stored as integer paise.
- Exam patterns, marking rules and subject weightage are data, editable without code changes.
- One in-progress attempt per student per test, enforced by a partial unique index.
- `docker-compose.yml` at repo root and migrations in `backend/migrations/` (deviation from the original plan's layout).

**Fixed**
- Exam detail endpoint filtered patterns by reassigning the ORM relationship, which could delete inactive patterns on commit; moved the filter into the query.

---

<!--
Template for new entries (copy above the previous entry):

### YYYY-MM-DD — Week N: Title

**Added**
-

**Changed**
-

**Fixed**
-

**Removed**
-

**Decisions**
-
-->

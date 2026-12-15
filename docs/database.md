# Database design

PostgreSQL 16. Models live in `backend/app/models/`; the migration is in
`backend/migrations/versions/`. Change a model, then run
`alembic revision --autogenerate -m "..."` and review the file it writes.

## Tables by area

| Area | Tables | Notes |
|---|---|---|
| Users | `users`, `auth_tokens`, `user_examinations` | **Not used yet:** accounts, roles and chosen examinations currently live in `backend/data/users.csv`, admin/security actions in `backend/data/audit_log.csv` (see TRACKER.md). |
| Users (planned) | `users`, `auth_tokens`, `user_examinations` | Roles: `student`, `admin`. Tokens store only a hash. `user_examinations` drives the exam-selection dashboard. |
| Catalogue | `exam_categories`, `examinations`, `exam_patterns`, `marking_schemes`, `subjects`, `examination_subjects`, `topics`, `syllabus_documents` | `exam_categories` groups exams (General, State AE). Subjects are shared between exams. `syllabus_documents` links each exam to its official syllabus PDFs (several allowed per year, unique by URL). `topics.parent_id` gives topic → subtopic. |
| Question bank | `questions`, `question_options`, `question_examinations`, `question_media`, `question_revisions` | MCQ / MSQ / NAT. Markdown + LaTeX text. Each save writes a full snapshot to `question_revisions`. |
| Documents | `documents` | Private source files (papers, answer keys, notes). The file is in storage; the row keeps its storage key, SHA-256 (each file stored once), exam, year, paper and kind. `questions.source_document_id` / `source_page` link a question to where it came from. |
| Mock tests | `mock_tests`, `mock_test_sections`, `mock_test_questions` | Full-length, subject-wise, topic-wise or previous-year. Each section points at a marking scheme. |
| Attempts | `attempts`, `attempt_responses` | Server-side timing. One response row per question, upserted by autosave. |
| Commerce | `test_series`, `test_series_items`, `coupons`, `orders`, `payments`, `payment_webhook_events`, `entitlements` | Money in paise (integers). |
| Audit | `audit_logs` | Append-only record of admin actions, payments and submissions. |

```
examinations ─┬─< exam_patterns >── marking_schemes
              ├─< examination_subjects >── subjects ─< topics ─< topics (subtopics)
              └─< mock_tests ─< mock_test_sections ─< mock_test_questions >── questions ─< question_options
                                    │
users ─< attempts ─< attempt_responses ───────────────────┘
users ─< orders ─< payments           test_series ─< test_series_items >── mock_tests
users ─< entitlements >── test_series
```

## Data-driven exam rules

Nothing about a particular exam is hard-coded:

- **Marking schemes** are JSON rules per question type, applied by
  `app/evaluation/scoring.py`:
  ```json
  {"MCQ": {"negative_fraction": "1/3"},
   "MSQ": {"negative_fraction": "0", "partial": "none"},
   "NAT": {"negative_fraction": "0"}}
  ```
  `negative_marks` gives an absolute deduction (ICAR-style +4/−1).
  MSQ `partial` can be `none` or `proportional`. Fractions are exact, so
  three wrong 1-mark GATE MCQs cost exactly 1 mark.
- **Exam patterns** give duration, question count, marks and a section
  blueprint for each year a pattern takes effect. An exam can have several
  papers in one year (e.g. UPPSC AE Prelims, Mains Paper 1, Mains Paper 2):
  each paper is one row, unique by (examination, year, name) and ordered by
  `display_order`. Blueprint flags: `qualifying`, `separately_timed`, `contents`.
- **`examination_subjects.is_general`** marks General Hindi / General Studies
  subjects; the exam page lists them in their own section after the technical syllabus.
- **Subjects** may carry a `description` for syllabi written as a paragraph
  rather than a topic list (e.g. BPSC General Hindi).
- A single question can override its negative marks
  (`mock_test_questions.negative_marks_override`).

## Integrity rules enforced by the database

- A NAT question must have `nat_answer_min <= nat_answer_max`.
- A previous-year question must record its exam and year.
- A student can have at most **one in-progress attempt per test**
  (partial unique index `uq_attempts_one_in_progress`), which blocks double starts.
- One response row per attempt and question. `client_seq` lets the server
  ignore stale autosaves that arrive out of order after a reconnect.
- Orders carry a unique `idempotency_key`. Razorpay order, payment and webhook
  event IDs are unique, so retries and duplicate webhooks are no-ops.
- Enums are stored as VARCHAR with CHECK constraints (not native PostgreSQL
  enums), so adding a value is a simple migration.

## Answer-key secrecy

`mock_tests.answer_key_release_at` controls when correct options, NAT ranges and
solutions may be sent to students. The test-taking API (`/api/v1/attempts/...`) never
sends `is_correct`, the NAT range or the solution while a test is running, and results
(score, answers, solutions) are only returned after that time (immediately when it is empty).

## Question bank notes (Week 3)

- `questions.created_by_id`, `reviewed_by_id`, `question_media.uploaded_by_id` and
  `question_revisions.changed_by_id` hold user ids from the CSV user store, with no foreign key.
- `questions.review_note`: why a reviewer sent the question back to draft.
- `question_revisions.snapshot`: the full question (text, options, answer, links) at each version.
- `examinations.admin_edited`, `subjects.admin_edited`, `topics.admin_edited`: changed in the admin
  catalogue, so the seed script leaves the row alone.

## Documents and question IDs (migration 0008)

- `documents`: one row per uploaded file. `storage_key` is a path made by the app
  (`{kind}/{exam}/{year}/{random}.pdf`) in `DOCUMENTS_DIR` now, and the object key in cloud storage
  (Cloudflare R2 / S3) after deployment; `sha256` is unique, so the same file cannot be uploaded twice.
- `questions.code`: readable, unique question ID (`AG-` + subject code + 4-digit number, e.g.
  `AG-SWCE-0001`, or one given in the import). Existing questions were numbered per subject in id order.
  It does not change when the question is edited.
- `questions.source_document_id` (SET NULL on delete; the app refuses to delete a document that questions
  point to) and `questions.source_page`.
- `questions.source` may now also be `ai_generated`.
- Marks and negative marks stay in the exam's marking scheme (`marking_schemes`), not on each question:
  the same question can be worth different marks in different exams.

## Mock test engine (migration 0009)

- `mock_test_questions.snapshot`: frozen copy of the question (text, options with `is_correct`, NAT
  range, solution, subject and topic names) taken when the test is published. Students are served it
  and it is marked against it, so edits in the question bank never change a test already taken.
  Unpublishing (allowed only before anyone has taken the test) clears it.
- `attempt_responses.selected_positions` (renamed from `selected_option_ids`): chosen options by
  position in the snapshot (0 = A). Option rows are recreated when a question is edited, so ids would
  not be stable.
- `attempts.attempt_number`: 1 for a student's first attempt at a test; only those are ranked.
- `attempts.user_id` and `mock_tests.created_by_id` are CSV user ids (foreign keys to `users` removed).
- `mock_tests.published_at`.
- Timing: `started_at` and `deadline_at` come from the server clock (`app/core/clock.py`). Saves are
  accepted until 60 s after the deadline (network delay); after that the attempt is submitted
  automatically, also when the student never comes back (checked whenever tests, results or rankings
  are read). `attempt_responses.client_seq` drops saves that arrive out of order.
- `attempts.section_scores` holds per-section totals; per-question `is_correct` and `marks_awarded`
  are stored on `attempt_responses`.

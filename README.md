# Agricultural Engineering Mock Test Platform

**Live site: [agriengg-tests.in](https://agriengg-tests.in)**

Mock tests for Agricultural Engineering competitive examinations in India: GATE AG, ICAR PG, ICAR T-3/T-4,
BPSC AE, RPSC AAE, UPPSC AE and CWC AM, with the syllabus, previous-year papers and mock tests in each exam's
own pattern.

| Page | Link |
| --- | --- |
| Home | [agriengg-tests.in](https://agriengg-tests.in) |
| Mock tests | [agriengg-tests.in/mock-tests](https://agriengg-tests.in/mock-tests) |
| Previous-year papers | [agriengg-tests.in/papers](https://agriengg-tests.in/papers) |
| Syllabus | [agriengg-tests.in/syllabus](https://agriengg-tests.in/syllabus) |
| Free tests | [agriengg-tests.in/demo](https://agriengg-tests.in/demo) |
| Test series | [agriengg-tests.in/series](https://agriengg-tests.in/series) |
| Exam notifications | [agriengg-tests.in/notices](https://agriengg-tests.in/notices) |
| Agriculture current affairs | [agriengg-tests.in/current-affairs](https://agriengg-tests.in/current-affairs) |
| Research papers | [agriengg-tests.in/research](https://agriengg-tests.in/research) |

This code is published for reference only; see [LICENSE](LICENSE). The question bank and papers are not in
this repository.

**Stack:** Next.js 16 (TypeScript) · FastAPI · SQLAlchemy 2 · Alembic · PostgreSQL 16

## Run locally

```bash
cd backend && python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt && cp .env.example .env
alembic upgrade head && python -m app.seed.run
uvicorn app.main:app --reload          # API on port 8000
pytest                                  # tests (in-memory database)

cd frontend && npm install && npm run dev   # website on port 3000
```

## Scheduled jobs

- Every morning at 7:30 `python -m app.notices.fetch` reads exam notices (BPSC, GATE) and agriculture news
  (ICAR, FAO, Down To Earth). Every 14 days it also searches arXiv for new agriculture research papers.
  Everything waits in Admin for approval before it is shown.

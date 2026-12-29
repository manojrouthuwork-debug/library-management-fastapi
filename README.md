# Library Management System (FastAPI + PostgreSQL)

A beginner-friendly, interview-ready REST API backend that teaches how a real-world system is designed, specified, built, tested, and deployed — phase by phase.

> **Core Project Rule ([`AGENTS.md`](AGENTS.md)):** Every decision must be recorded in spec files, so that context won't be lost.

## What Are We Building?

A backend API that helps a college or community library manage books, members, borrowing/returns, fines, reports, and staff authentication (**Admin** / **Librarian** roles).

Interact via **Swagger UI** (`/docs`) and automated **Pytest** tests against PostgreSQL.

## Current Status

**Version 1 MVP — all 8 phases complete** (see [`docs/06_project_roadmap.md`](docs/06_project_roadmap.md)).

**New learners:** follow the full step-by-step guide in [`docs/09_local_setup_guide.md`](docs/09_local_setup_guide.md) (paths, credentials, Swagger, Pytest, troubleshooting).

## Quick Start (Local Python)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # edit secrets if needed
docker compose up -d postgres
alembic upgrade head
python -m scripts.seed --demo
uvicorn app.main:app --reload
```

- API: http://127.0.0.1:8000  
- Swagger: http://127.0.0.1:8000/docs  
- Login: Swagger **Authorize** (`/api/v1/auth/token`) or `POST /api/v1/auth/login` with credentials from `.env`

## Quick Start (Docker — API + PostgreSQL)

```bash
cp .env.example .env
docker compose up --build
```

- API: http://127.0.0.1:8000 (migrations + admin seed run on container start — `DEC-025`)  
- Postgres: `localhost:5432` (`library_db` + `library_test_db` on first volume init)

## Running Tests

Requires PostgreSQL with **`library_test_db`** (created automatically by `docker/postgres-init.sql` on first `postgres` volume init, or by `tests/conftest.py` at runtime).

```bash
docker compose up -d postgres
pip install -r requirements.txt
pytest
```

Tests **refuse to run** if `TEST_DATABASE_URL` equals `DATABASE_URL` (`DEC-026`).

## Key Decisions

Tracked in [`docs/07_decisions_log.md`](docs/07_decisions_log.md) — borrow limits (`DEC-020`), JWT auth (`DEC-023`), reports (`DEC-024`), Docker (`DEC-025`), Pytest isolation (`DEC-026`), and more.

| Area | Decision |
| :--- | :--- |
| Borrow duration | **14 days** |
| Fine rate | **₹5 / overdue day** |
| API prefix | `/api/v1` |
| Overdue | Derived from `due_date` (not stored as DB status) |

## Specification Docs

| Document | Purpose |
| :--- | :--- |
| [`docs/01_project_overview.md`](docs/01_project_overview.md) | Scope, stack, glossary |
| [`docs/02_requirements.md`](docs/02_requirements.md) | `FR-*` / `NFR-*` |
| [`docs/03_database_design.md`](docs/03_database_design.md) | Schema & constraints |
| [`docs/04_api_specification.md`](docs/04_api_specification.md) | REST contract |
| [`docs/05_business_rules.md`](docs/05_business_rules.md) | `BR-*` rules |
| [`docs/06_project_roadmap.md`](docs/06_project_roadmap.md) | 8-phase build guide |
| [`docs/07_decisions_log.md`](docs/07_decisions_log.md) | ADR log |
| [`docs/08_testing_strategy.md`](docs/08_testing_strategy.md) | Pytest matrix |
| [`docs/09_local_setup_guide.md`](docs/09_local_setup_guide.md) | **Local setup & usage** (clone → run → Swagger → tests) |

## Teaching Loop

1. Understand → 2. Learn one concept → 3. Build → 4. Test (Swagger / Pytest) → 5. Explain why → 6. Record decisions in specs.
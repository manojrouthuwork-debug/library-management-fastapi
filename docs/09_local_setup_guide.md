# 09 — Local Setup & Usage Guide (For Learners)

**Document Version:** 1.0  
**Status:** Approved Baseline  
**Audience:** Anyone cloning the repo with basic Python + Docker skills  
**Related Decisions:** `DEC-025` (Docker bootstrap), `DEC-026` (Pytest DB isolation), `DEC-023` (login paths)

> **Before coding or deploying:** Read [`01_project_overview.md`](01_project_overview.md) for *what* the system does. Use **this guide** for *how to run it on your machine*.

---

## 1. What You Are Running

| Component | Purpose |
| :--- | :--- |
| **FastAPI** | HTTP API under `/api/v1` |
| **PostgreSQL 16** | Real database (constraints, transactions, `FOR UPDATE`) |
| **Alembic** | Versioned schema migrations |
| **`scripts/seed.py`** | Bootstrap admin/librarian and optional demo catalog |
| **Swagger UI** (`/docs`) | Interactive client — no separate frontend in v1 |
| **JWT** | Staff login; Bearer token on protected routes |

**No authentication required:**

- `GET /api/v1/health`
- `POST /api/v1/auth/login` (JSON)
- `POST /api/v1/auth/token` (form — for Swagger **Authorize**)

**All other `/api/v1/*` routes** require:

```http
Authorization: Bearer <access_token>
```

---

## 2. Prerequisites

| Requirement | Notes |
| :--- | :--- |
| **Python 3.9+** | Use a virtual environment (`.venv`) |
| **Docker + Docker Compose** | Recommended for PostgreSQL (no local PG install required) |
| **Git** | Clone the repository |
| **Free ports** | `5432` (Postgres), `8000` (API when using full Docker stack) |

**Clone example:**

```bash
git clone https://github.com/manojrouthuwork-debug/library-management-fastapi.git
cd library-management-fastapi
```

---

## 3. Choose Your Path

| Path | Best for | API process | Postgres |
| :--- | :--- | :--- | :--- |
| **A — Local Python + Docker Postgres** | Learning & daily development (`--reload`) | On your machine | Docker container |
| **B — Full Docker Compose** | One-command demo (`api` + `postgres`) | Docker container | Docker container |

Both paths use the same `.env` pattern (copy from `.env.example`).

---

## 4. Path A — Local Python + Docker Postgres (Recommended)

### 4.1 Virtual environment and dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate
# Windows: .venv\Scripts\activate

pip install -r requirements.txt
```

### 4.2 Environment file

```bash
cp .env.example .env
```

| Variable | Learner should know |
| :--- | :--- |
| `DATABASE_URL` | App data → database `library_db` |
| `TEST_DATABASE_URL` | **Pytest only** → `library_test_db` (must **not** equal `DATABASE_URL`) |
| `ADMIN_USERNAME` / `ADMIN_PASSWORD` | Bootstrap admin (`scripts.seed --admin` / `--demo`) |
| `SEED_STAFF_*` | Demo librarian used with `--demo` |
| `JWT_SECRET_KEY` | Signs tokens — change before any shared deployment |

**Default credentials** (from `.env.example` — change in your `.env`):

| Role | Username | Default password | Created by |
| :--- | :--- | :--- | :--- |
| Admin | `admin` | `ChangeMe123!` | `--admin` or `--demo` |
| Librarian (demo) | `librarian` | `ChangeMeLib123!` | `--demo` or `--staff` |

Never commit `.env` (it is gitignored).

### 4.3 Start PostgreSQL

```bash
docker compose up -d postgres
```

On **first** creation of the Postgres data volume, `docker/postgres-init.sql` also creates **`library_test_db`** for Pytest.

Verify:

```bash
docker compose ps
```

The `postgres` service should report **healthy**.

### 4.4 Run migrations

```bash
alembic upgrade head
```

This creates all tables (`users`, `categories`, `books`, `members`, `borrow_records`, …). See [`03_database_design.md`](03_database_design.md).

### 4.5 Seed data

```bash
python -m scripts.seed --demo
```

| Flag | What it does |
| :--- | :--- |
| `--admin` | Bootstrap **ADMIN** only (from `ADMIN_*` in `.env`) |
| `--staff` | Demo **LIBRARIAN** only (`SEED_STAFF_*`) |
| `--demo` | Admin + librarian + sample categories, books, members |

### 4.6 Start the API

```bash
uvicorn app.main:app --reload
```

| URL | Use |
| :--- | :--- |
| http://127.0.0.1:8000/docs | Swagger UI (primary manual testing) |
| http://127.0.0.1:8000/redoc | ReDoc |
| http://127.0.0.1:8000/api/v1/health | Health check (no auth) |

Expected health response:

```json
{ "status": "ok", "database": "connected" }
```

---

## 5. Path B — Full Docker Compose (API + Postgres)

```bash
cp .env.example .env
docker compose up --build
```

The **api** container (`DEC-025`):

1. Runs `alembic upgrade head`
2. Runs `python -m scripts.seed --admin`
3. Starts `uvicorn` on port **8000**

Open: http://127.0.0.1:8000/docs  

**Note:** The container seed runs **`--admin` only**, not full `--demo`. For sample books/members, run from your host (with `.venv` and `DATABASE_URL` pointing at `localhost:5432`):

```bash
python -m scripts.seed --demo
```

(Idempotent — safe if admin already exists.)

Stop stack:

```bash
docker compose down
```

Data survives in Docker volume `lms_postgres_data` unless you remove volumes.

---

## 6. Using Swagger UI

### 6.1 Authorize

1. Open `/docs`.
2. Click **Authorize**.
3. Enter **username** / **password** (OAuth2 password flow → `POST /api/v1/auth/token`).
4. Confirm — protected endpoints send `Authorization: Bearer …`.

Alternatively, call **POST /api/v1/auth/login** with JSON:

```json
{
  "username": "admin",
  "password": "ChangeMe123!"
}
```

Use your actual `ADMIN_PASSWORD` from `.env` if you changed it.

### 6.2 Suggested first walkthrough

Aligned with [`08_testing_strategy.md`](08_testing_strategy.md) §5:

1. `GET /api/v1/health` → `database: connected`
2. Log in as **admin**
3. `POST /api/v1/users` → create a **LIBRARIAN**
4. Log in as that librarian → `GET /api/v1/users` → **403**
5. Create category → book → members
6. `POST /api/v1/borrow/issue` → check `due_date` (+14 days) and `available_copies`
7. `POST /api/v1/borrow/return/{record_id}` → fines if overdue
8. `GET /api/v1/reports/dashboard` → counts match your actions

Business rules (max 5 active borrows, no duplicate same book, fines, etc.): [`05_business_rules.md`](05_business_rules.md).

---

## 7. Running Pytest

```bash
docker compose up -d postgres
source .venv/bin/activate
pip install -r requirements.txt
pytest
```

| Rule | Detail |
| :--- | :--- |
| Test database | `TEST_DATABASE_URL` → `library_test_db` |
| Safety | Tests **abort** if `TEST_DATABASE_URL` == `DATABASE_URL` (`DEC-026`) |
| Cleanup | Tables truncated after each test (services call real `commit()`) |

Expected: all tests pass (see CI/local output for current count).

---

## 8. Project Layout (Where Code Lives)

```text
app/
  main.py                 # FastAPI app, logging middleware
  api/v1/                 # HTTP routes (thin)
  services/               # Business logic, transactions
  models/                 # SQLAlchemy ORM
  schemas/                # Pydantic validation / responses
  core/                   # config, database, security, deps, errors
alembic/                  # Migrations
scripts/seed.py           # Bootstrap & demo data
tests/                    # Pytest suite
docs/01–09                # Specifications (you are reading 09)
```

**Spec reading order for learners:** `01` → `04` (API) → `05` (rules) → `06` (phases) → `07` (decisions).

---

## 9. Troubleshooting

| Symptom | Likely cause | What to do |
| :--- | :--- | :--- |
| DB `unreachable` on health | Postgres not running | `docker compose up -d postgres` |
| `relation "users" does not exist` | Migrations not applied | `alembic upgrade head` |
| `401` on `/books` | Missing/expired token | **Authorize** again in Swagger |
| Login `401` | Password ≠ `.env` | Use `ADMIN_PASSWORD` from `.env` or re-run seed |
| Port `5432` already in use | Another Postgres | Stop other service or change compose port mapping |
| Pytest refuses to start | Dev DB == test DB | Use distinct URLs in `.env` |
| Docker API has no demo books | Only `--admin` in container | Run `python -m scripts.seed --demo` on host |

---

## 10. Security (Local vs Production)

For **solo learning on your laptop**, `.env.example` defaults are acceptable.

Before sharing or going online:

- Set strong `ADMIN_PASSWORD`, `JWT_SECRET_KEY`, and Postgres credentials.
- Keep `.env` out of Git.
- Plan HTTPS and hosting (`OPEN-007` in [`07_decisions_log.md`](07_decisions_log.md)).

Version 1: **only staff** (`ADMIN`, `LIBRARIAN`) log in — library **members** are records, not accounts.

---

## 11. Quick Reference (Copy-Paste)

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt && cp .env.example .env
docker compose up -d postgres && alembic upgrade head
python -m scripts.seed --demo
uvicorn app.main:app --reload
# Browser: http://127.0.0.1:8000/docs → Authorize as admin
```
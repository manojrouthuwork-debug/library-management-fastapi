# 07 — Decisions Log (Architecture & Product Decisions)

> **Golden Rule ([`../AGENTS.md`](../AGENTS.md)):** Every decision must be recorded in spec files, so that context won't be lost.

Whenever any decision is made, revised, or superseded, add or update an entry below **and** update every affected spec file in the same change.

---

## 1. Status Legend

- **Accepted** — Finalized baseline decision; follow this during implementation.
- **Open** — Needs a decision before implementing the affected phase.
- **Superseded** — Replaced by a newer `DEC-XXX` entry (kept for historical context; never silently delete!).

---

## 2. Finalized Decisions

### `DEC-001` — Learner Profile & Teaching Style
- **Date:** 2026-12-29
- **Status:** Accepted
- **Decision:** Design the project, explanations, and code for learners with **basic Python knowledge (loops, functions, OOP)** using a 6-step teaching loop (Understand → Learn concept → Write code → Test → Explain why → Record decisions).
- **Rationale:** Balances clarity for beginners with real backend patterns suitable for fresher/backend interviews.
- **Alternatives Considered:** Complete beginner mode (too slow / omits OOP & layering), intermediate mode (assumes FastAPI/SQL fluency).
- **Affected Specs:** `AGENTS.md`, `README.md`, `docs/01_project_overview.md`, `docs/06_project_roadmap.md`.

### `DEC-002` — Primary Database: PostgreSQL
- **Date:** 2026-12-29
- **Status:** Accepted
- **Decision:** Use **PostgreSQL** from the start (with SQLAlchemy 2.x and Alembic).
- **Rationale:** Production-grade relational features (`CHECK` constraints, `NUMERIC`, `TIMESTAMPTZ`, `SELECT ... FOR UPDATE` row locking) make this genuinely interview-ready.
- **Alternatives Considered:** SQLite (simpler setup but weak concurrency/locking semantics), MySQL.
- **Affected Specs:** `docs/01_project_overview.md`, `docs/03_database_design.md`, `docs/06_project_roadmap.md`, `docs/08_testing_strategy.md`.

### `DEC-003` — Default Borrowing Duration: 14 Days
- **Date:** 2026-12-29
- **Status:** Accepted
- **Decision:** Set default borrowing duration to **14 days** (`due_date = issue_date + 14 days`), stored as a configurable setting (`BORROW_DURATION_DAYS=14`).
- **Rationale:** Standard college/public library lending window; keeping it in settings avoids magic numbers.
- **Alternatives Considered:** 7 days, 30 days.
- **Affected Specs:** `docs/01_project_overview.md`, `docs/02_requirements.md`, `docs/05_business_rules.md`, `docs/06_project_roadmap.md`.

### `DEC-004` — Late Return Fine Rate: ₹5 per Overdue Day
- **Date:** 2026-12-29
- **Status:** Accepted
- **Decision:** Charge **₹5.00 per overdue day** (`Decimal("5.00")`), configured via `FINE_PER_DAY=5.00`. Stored as `NUMERIC(10, 2)` — never `float`.
- **Rationale:** Clear, realistic college library rate; exact decimal math demonstrates good financial data handling.
- **Alternatives Considered:** ₹2/day, ₹10/day.
- **Affected Specs:** `docs/01_project_overview.md`, `docs/02_requirements.md`, `docs/03_database_design.md`, `docs/05_business_rules.md`.

### `DEC-005` — User Roles: Admin + Librarian Only
- **Date:** 2026-12-29
- **Status:** Accepted
- **Decision:** Support two application roles: **`ADMIN`** and **`LIBRARIAN`**. Only `ADMIN` can manage application users (`/users`).
- **Rationale:** Keeps RBAC meaningful and interview-relevant without over-complicating v1.
- **Alternatives Considered:** Single admin role (no RBAC), Admin + Librarian + Member (adds self-service portal scope).
- **Affected Specs:** `docs/01_project_overview.md`, `docs/02_requirements.md`, `docs/03_database_design.md`, `docs/04_api_specification.md`.

### `DEC-006` — Authentication Scope: Staff Login Only
- **Date:** 2026-12-29
- **Status:** Accepted
- **Decision:** **Only Admins and Librarians log in.** Library members are managed as database records in `members` and do not have login credentials in Version 1.
- **Rationale:** Avoids building member registration/password-reset/self-service flows in the initial MVP.
- **Alternatives Considered:** Allowing all users including members to log in.
- **Affected Specs:** `docs/01_project_overview.md`, `docs/02_requirements.md`, `docs/03_database_design.md`, `docs/05_business_rules.md`.

### `DEC-007` — Versioned REST API Prefix (`/api/v1`) & Standardized Envelopes
- **Date:** 2026-12-29
- **Status:** Accepted
- **Decision:** Prefix all API routes with `/api/v1`, paginate list endpoints with `{items, total, skip, limit}`, and return errors as `{error_code, message, details}`.
- **Rationale:** Real-world API hygiene makes frontend integration and automated testing predictable.
- **Alternatives Considered:** Unversioned routes, ad-hoc FastAPI `detail` strings.
- **Affected Specs:** `docs/04_api_specification.md`, `docs/06_project_roadmap.md`.

### `DEC-008` — Derived `OVERDUE` Status (No Scheduled Cron Job)
- **Date:** 2026-12-29
- **Status:** Accepted
- **Decision:** Persist only `'BORROWED'` and `'RETURNED'` in `borrow_records.status`. Derive **`OVERDUE`** dynamically whenever `status = 'BORROWED' AND due_date < today` (exposed via `display_status` and `is_overdue`).
- **Rationale:** Eliminates stale statuses and removes the need for background schedulers/Celery in v1.
- **Alternatives Considered:** Nightly cron job mutating rows to `OVERDUE`.
- **Affected Specs:** `docs/03_database_design.md`, `docs/04_api_specification.md`, `docs/05_business_rules.md`.

### `DEC-009` — Title-Level Multi-Copy Inventory Model
- **Date:** 2026-12-29
- **Status:** Accepted
- **Decision:** Store `total_copies` and `available_copies` directly on `books` with PostgreSQL `CHECK (available_copies >= 0 AND available_copies <= total_copies)`.
- **Rationale:** Simple, beginner-friendly schema that directly teaches atomic inventory updates and consistency constraints.
- **Alternatives Considered:** Separate `book_copies` physical barcode table (deferred to v2 if barcode tracking is ever required).
- **Affected Specs:** `docs/01_project_overview.md`, `docs/03_database_design.md`, `docs/05_business_rules.md`.

### `DEC-010` — Soft Deactivation & `ON DELETE RESTRICT`
- **Date:** 2026-12-29
- **Status:** Accepted
- **Decision:** Use `ON DELETE RESTRICT` on all foreign keys. Members and staff users are deactivated (`is_active = false`), never deleted. Categories with books and books with borrow records cannot be hard-deleted (`409 Conflict`).
- **Rationale:** Protects borrowing history, audit trails, and reporting accuracy.
- **Alternatives Considered:** `ON DELETE CASCADE` (dangerous — silently destroys history), `SET NULL` (breaks reports).
- **Affected Specs:** `docs/02_requirements.md`, `docs/03_database_design.md`, `docs/05_business_rules.md`.

### `DEC-011` — Server-Side `issued_by`, Dates, and Fine Calculation
- **Date:** 2026-12-29
- **Status:** Accepted
- **Decision:** Never accept `issued_by`, `issue_date`, `return_date`, or `fine_amount` from client request bodies on issue/return endpoints. Always derive them server-side (and `issued_by` from JWT in Phase 6+).
- **Rationale:** Prevents client tampering and keeps business logic centralized in the service layer.
- **Alternatives Considered:** Allowing client-supplied dates/fines (insecure, error-prone).
- **Affected Specs:** `docs/02_requirements.md`, `docs/04_api_specification.md`, `docs/05_business_rules.md`.

### `DEC-012` — Atomic Transactions with Row-Level Locking (`FOR UPDATE`)
- **Date:** 2026-12-29
- **Status:** Accepted
- **Decision:** Execute book issue, book return, and `total_copies` updates inside single SQLAlchemy transactions with PostgreSQL row locks (`SELECT ... FOR UPDATE`). On return, lock `borrow_records` first, then `books`.
- **Rationale:** Prevents race conditions when two librarians issue the last copy or double-submit a return simultaneously; consistent lock ordering prevents deadlocks.
- **Alternatives Considered:** Unprotected read-then-write updates (vulnerable to lost updates).
- **Affected Specs:** `docs/02_requirements.md`, `docs/03_database_design.md`, `docs/05_business_rules.md`, `docs/06_project_roadmap.md`.

### `DEC-013` — Staged Auth Implementation (Build Core Flows, Then Lock Down in Phase 6)
- **Date:** 2026-12-29
- **Status:** Accepted
- **Decision:** Implement Categories/Books (Phase 3), Members (Phase 4), and Borrow/Return (Phase 5) before wiring JWT authentication in Phase 6 (using a clearly marked temporary `get_current_issuer_id()` dependency in Phase 5). In Phase 6, apply `Depends(get_current_user)` across all business routers before moving to Reports/Testing.
- **Rationale:** Matches the beginner teaching roadmap so learners master CRUD, SQL, and transactions before tackling JWT & RBAC.
- **Alternatives Considered:** Implementing auth first in Phase 2 (higher upfront cognitive load).
- **Affected Specs:** `docs/06_project_roadmap.md`.

### `DEC-014` — Layered Project Architecture
- **Date:** 2026-12-29
- **Status:** Accepted
- **Decision:** Organize code into `core/`, `models/`, `schemas/`, `services/`, and `api/v1/`.
- **Rationale:** Clear separation of HTTP handling, validation, business logic, and ORM persistence — easy to read and unit-test.
- **Alternatives Considered:** Single-file `main.py` (unmaintainable), heavyweight DDD/hexagonal layers (over-engineering for v1).
- **Affected Specs:** `docs/02_requirements.md`, `docs/06_project_roadmap.md`.

### `DEC-015` — Mandatory Spec-Sync & Decision Logging Governance
- **Date:** 2026-12-29
- **Status:** Accepted
- **Decision:** Every product, architecture, schema, API, business rule, or workflow decision must be recorded in `docs/07_decisions_log.md` and propagated to affected spec files immediately so context is never lost.
- **Rationale:** Explicitly required by the project owner; keeps specs as the single source of truth across sessions and contributors.
- **Affected Specs:** `AGENTS.md`, `README.md`, all files in `docs/`.

### `DEC-016` — ISBN Normalization Before Uniqueness Check
- **Date:** 2026-12-29
- **Status:** Accepted
- **Decision:** Strip spaces/hyphens and uppercase `'X'` on ISBN input before saving and checking uniqueness.
- **Rationale:** Prevents duplicate entries like `978-0-13-468599-1` and `9780134685991`.
- **Affected Specs:** `docs/03_database_design.md`, `docs/04_api_specification.md`, `docs/05_business_rules.md`, `docs/08_testing_strategy.md`.

### `DEC-017` — Phase 1 Core Dependencies & Python 3.9+ Compatibility
- **Date:** 2026-12-29
- **Status:** Accepted
- **Decision:** Use `fastapi>=0.115.0`, `uvicorn[standard]>=0.30.0`, `pydantic-settings>=2.5.0`, `sqlalchemy>=2.0.35`, `psycopg[binary]>=3.2.0` (v3 driver with `postgresql+psycopg://`), and `alembic>=1.13.0`, keeping source files compatible with Python 3.9+ via `from __future__ import annotations`.
- **Rationale:** `psycopg` v3 is the modern SQLAlchemy 2.x PostgreSQL driver, and Python 3.9.6 is currently installed on the host machine. Auth packages (`PyJWT`, password hashing) will be added in Phase 6 (`OPEN-004` partially resolved).
- **Alternatives Considered:** `psycopg2-binary` (older v2 driver), requiring Python 3.12+ immediately before Phase 1.
- **Affected Specs:** `docs/01_project_overview.md`, `docs/06_project_roadmap.md`, `requirements.txt`, `.env.example`.

### `DEC-018` — Default Library Timezone (`Asia/Kolkata`)
- **Date:** 2026-12-29
- **Status:** Accepted
- **Decision:** Configure `LIBRARY_TIMEZONE="Asia/Kolkata"` (configurable via `.env`) for determining the library's current calendar date (`issue_date`, `due_date`, `return_date`, and `overdue_days`).
- **Rationale:** Matches the ₹5/day fine currency and Indian college library scenario while remaining configurable per deployment.
- **Alternatives Considered:** Hardcoding `UTC` (can shift late-evening local returns across midnight).
- **Affected Specs:** `docs/05_business_rules.md`, `app/core/config.py`, `.env.example`.

### `DEC-019` — Docker Compose PostgreSQL 16 for Local Development & Testing
- **Date:** 2026-12-29
- **Status:** Accepted
- **Decision:** Provide `docker-compose.yml` running `postgres:16-alpine` on port `5432` with persistent volume `lms_postgres_data`, provisioning both `library_db` and `library_test_db`.
- **Rationale:** Host machine has no local PostgreSQL installation; Docker Compose gives learners an instant, reproducible PostgreSQL 16 instance matching production behavior.
- **Alternatives Considered:** Installing PostgreSQL via Homebrew on host, falling back to SQLite (rejected per `DEC-002`).
- **Affected Specs:** `docs/06_project_roadmap.md`, `docs/08_testing_strategy.md`, `docker-compose.yml`.

### `DEC-020` — Maximum Active Borrows Per Member (5)
- **Date:** 2026-12-29
- **Status:** Accepted
- **Decision:** Each member may hold at most **5** concurrently active (`status = 'BORROWED'`) borrow records. The limit is configurable via `MAX_BORROWS_PER_MEMBER` in settings (default `5`). Exceeding the limit returns `400` with error code `MAX_BORROWS_EXCEEDED`.
- **Rationale:** Mirrors realistic library policy, gives learners a clear business-rule check before stock locking, and keeps abuse scenarios bounded without complex rules.
- **Alternatives Considered:** Unlimited borrows in v1 (simpler but less realistic); fixed hard-coded `3` (less flexible).
- **Affected Specs:** `docs/02_requirements.md`, `docs/05_business_rules.md`, `docs/04_api_specification.md`, `app/core/config.py`, `.env.example`.

### `DEC-021` — No Duplicate Active Borrow of Same Book by Same Member
- **Date:** 2026-12-29
- **Status:** Accepted
- **Decision:** A member cannot have more than one active (`BORROWED`) borrow record for the same `book_id` at the same time, even if `available_copies >= 2`. Issue attempts violate this rule with `400` / `DUPLICATE_ACTIVE_BORROW`.
- **Rationale:** Simplifies member experience and reporting; learners still learn multi-copy inventory when *different* members borrow the same title.
- **Alternatives Considered:** Allow duplicate active rows for the same `(member_id, book_id)` when stock allows (more flexible, harder to explain and query).
- **Affected Specs:** `docs/02_requirements.md`, `docs/05_business_rules.md`, `docs/04_api_specification.md`.

### `DEC-022` — Phase 5 Temporary Staff User & Issuer Dependency
- **Date:** 2026-12-29
- **Status:** Accepted (superseded in Phase 6 by JWT `current_user.id` per `DEC-013`)
- **Decision:** Until Phase 6 JWT auth, `scripts/seed.py --staff` (also run as part of `--demo`) creates a bootstrap `LIBRARIAN` user (`SEED_STAFF_USERNAME`, default `librarian`). `POST /borrow/issue` sets `issued_by` via FastAPI dependency `get_current_issuer_id()` that loads that user by username — **not** from the request body. `password_hash` is a non-login placeholder until Phase 6 replaces it with real hashing.
- **Rationale:** Satisfies `borrow_records.issued_by` FK and teaches dependency injection before JWT complexity.
- **Alternatives Considered:** Nullable `issued_by` (breaks audit trail); hard-coded user id `1` (fragile across databases).
- **Affected Specs:** `docs/06_project_roadmap.md`, `app/core/deps.py`, `scripts/seed.py`, `.env.example`, `app/core/config.py`.

### `DEC-023` — Phase 6 Auth Stack, Token Lifetime & Swagger Login Path
- **Date:** 2026-12-29
- **Status:** Accepted (supersedes Phase 5 issuer workaround in `DEC-022`)
- **Decision:** Use **`PyJWT`** for JWT signing/verification (`HS256`), **`pwdlib[bcrypt]`** with explicit **`BcryptHasher`** (avoids optional Argon2 dependency on learner machines) for password hashing, **`ACCESS_TOKEN_EXPIRE_MINUTES=60`** (configurable), JWT claims **`sub`** (user id as string) and **`role`** (informational only — every protected request still re-loads the user from PostgreSQL and checks `is_active`). Expose **`POST /auth/login`** with **JSON** (`username`, `password`) per API spec **and** **`POST /auth/token`** with **`application/x-www-form-urlencoded`** (OAuth2 password form) for Swagger UI **Authorize**. All routes except `GET /health` and the two login endpoints require `Authorization: Bearer <token>`.
- **Rationale:** JSON login matches the written API contract; OAuth2 form endpoint gives learners one-click Swagger auth without changing the primary login shape.
- **Alternatives Considered:** `python-jose` (older ecosystem); `passlib` (maintenance mode); JSON-only login (poor Swagger UX); trusting JWT `role` without DB lookup (unsafe if role changes).
- **Affected Specs:** `docs/04_api_specification.md`, `requirements.txt` (includes `python-multipart` for OAuth2 form login), `app/core/security.py`, `app/core/deps.py`, all protected `app/api/v1/*` routers, `scripts/seed.py`.

### `DEC-024` — Most-Borrowed Tie-Breaking Order
- **Date:** 2026-12-29
- **Status:** Accepted
- **Decision:** `GET /reports/most-borrowed` orders by `borrow_count` descending, then by `book_id` ascending when counts tie (stable, deterministic ranking for tests and Swagger demos).
- **Rationale:** SQL `ORDER BY COUNT DESC` alone is non-deterministic across databases/executions when ties exist; a secondary key is a standard reporting pattern.
- **Alternatives Considered:** Title alphabetical tie-break (less stable if titles change); random order (bad for tests).
- **Affected Specs:** `docs/05_business_rules.md`, `docs/04_api_specification.md`, `app/services/report_service.py`.

### `DEC-025` — Phase 8 Docker Compose API Service Bootstrap
- **Date:** 2026-12-29
- **Status:** Accepted
- **Decision:** Add a `Dockerfile` (Python 3.11-slim) and extend `docker-compose.yml` with an `api` service that waits for PostgreSQL health, runs `alembic upgrade head`, seeds the bootstrap `ADMIN` via `python -m scripts.seed --admin`, then starts `uvicorn` on port **8000**. PostgreSQL init script creates **`library_test_db`** for host-side Pytest.
- **Rationale:** Gives learners a one-command full stack (`docker compose up --build`) while keeping Pytest on a separate test database per `docs/08_testing_strategy.md`.
- **Alternatives Considered:** Manual migration/seed steps only (more error-prone); running Pytest inside the API container (slower iteration).
- **Affected Specs:** `docs/06_project_roadmap.md`, `README.md`, `Dockerfile`, `docker-compose.yml`, `docker/postgres-init.sql`.

### `DEC-026` — Pytest DB Cleanup Strategy (`TRUNCATE ... CASCADE`)
- **Date:** 2026-12-29
- **Status:** Accepted
- **Decision:** Integration tests use `TEST_DATABASE_URL`, refuse to run if it equals `DATABASE_URL`, migrate once per session, and **truncate all application tables with `RESTART IDENTITY CASCADE` after each test** because services legitimately call `commit()` (issue/return transactions cannot use a simple rolled-back outer transaction).
- **Rationale:** Matches real service behavior and PostgreSQL; simpler for learners than nested savepoint listeners.
- **Alternatives Considered:** Per-test transaction rollback only (breaks after `commit()`); SQLite in-memory (rejected in testing strategy).
- **Affected Specs:** `docs/08_testing_strategy.md`, `tests/conftest.py`.

### `DEC-027` — Dedicated Local Setup Guide (`docs/09_local_setup_guide.md`)
- **Date:** 2026-12-29
- **Status:** Accepted
- **Decision:** Maintain a learner-facing **local setup and usage** document as [`docs/09_local_setup_guide.md`](09_local_setup_guide.md), linked from `README.md`, covering Path A (venv + Docker Postgres), Path B (full Compose), Swagger walkthrough, Pytest, and troubleshooting.
- **Rationale:** README stays short; learners need one narrative spec for “clone → run → test” without hunting across phases 1–8.
- **Alternatives Considered:** README-only instructions (gets too long); wiki outside repo (violates context-preservation rule).
- **Affected Specs:** `README.md`, `docs/09_local_setup_guide.md`.

---

## 3. Open / Pending Decisions (Resolve Before Implementing Affected Phase)

| ID | Question | Impacted Phase | Default Suggestion | Status |
| :--- | :--- | :---: | :--- | :---: |
| **OPEN-001** | Should a member have a **maximum active borrow limit** (e.g., 3 or 5 books at once), or unlimited in v1? | Phase 5 | Optional configurable setting (`MAX_BORROWS_PER_MEMBER`, e.g., `5`) | **Resolved (`DEC-020`)** |
| **OPEN-002** | Can the same member borrow **two copies of the exact same book** simultaneously? | Phase 5 | Disallow duplicate active borrow of same `(book_id, member_id)` | **Resolved (`DEC-021`)** |
| **OPEN-003** | Which timezone defines "today" for `issue_date`, `due_date`, and `overdue_days`? | Phase 5 | `Asia/Kolkata` | **Resolved (`DEC-018`)** |
| **OPEN-004** | Exact PostgreSQL driver & auth packages (`psycopg` v3 vs `psycopg2-binary`; `PyJWT` vs `python-jose`; `pwdlib[bcrypt]` vs `bcrypt`) and pinned versions | Phase 1 / Phase 6 | `psycopg[binary]` (chosen), `PyJWT` + `pwdlib[bcrypt]` (pending Phase 6) | **Resolved (`DEC-017`, `DEC-023`)** |
| **OPEN-005** | JWT access token expiration duration | Phase 6 | `60` minutes (`ACCESS_TOKEN_EXPIRE_MINUTES=60`) | **Resolved (`DEC-023`)** |
| **OPEN-006** | Should `POST /auth/login` accept JSON only, or also provide an OAuth2 form endpoint so Swagger's built-in "Authorize" popup works directly? | Phase 6 | Keep JSON `POST /auth/login` + optionally add OAuth2-compatible `POST /auth/token` for Swagger | **Resolved (`DEC-023`)** |
| **OPEN-007** | Deployment target for Phase 8 (local Docker only vs Render / Railway / Fly.io / VPS) | Phase 8 | Local Docker Compose first, then pick cloud host | Open |

---

## 4. Template for New Decisions

Copy and append this template whenever a new decision is made:

```markdown
### `DEC-XXX` — <Short Title>
- **Date:** YYYY-MM-DD
- **Status:** Accepted | Superseded by DEC-YYY
- **Decision:** <What was decided — crisp and unambiguous.>
- **Rationale:** <Why this option was chosen.>
- **Alternatives Considered:** <Options rejected and briefly why.>
- **Affected Specs:** <List exact files updated.>
```


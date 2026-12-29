# 06 — Phase-by-Phase Implementation Roadmap

**Document Version:** 1.0  
**Status:** Approved Baseline  
**Learner Profile:** Basic Python knowledge (loops, functions, OOP)  
**Target Stack:** FastAPI + PostgreSQL + SQLAlchemy 2.x + Pydantic v2 + Alembic + JWT + Pytest

> **How to use this roadmap:** Build **one phase at a time**. Do not jump to Phase 5 before Phase 3 works in Swagger UI. Every time we make a new choice during implementation, record it in [`07_decisions_log.md`](07_decisions_log.md) first.

---

## 1. The 8-Phase Implementation Flow

```mermaid
flowchart LR
    P1["Phase 1\nEnvironment Setup"] --> P2["Phase 2\nDatabase & Alembic"]
    P2 --> P3["Phase 3\nCategories & Books"]
    P3 --> P4["Phase 4\nMembers"]
    P4 --> P5["Phase 5\nBorrow & Return"]
    P5 --> P6["Phase 6\nAuth & RBAC"]
    P6 --> P7["Phase 7\nReports & Stats"]
    P7 --> P8["Phase 8\nTesting & Docker"]
```

### Our 6-Step Teaching Loop (Repeat Every Phase)

1. **Understand** what we are building and which requirements (`FR-*` / `BR-*`) it satisfies.
2. **Learn** the single new backend concept needed for this phase.
3. **Build** the code cleanly, layer by layer.
4. **Test** every happy path and error path in Swagger UI (`/docs`) or Pytest.
5. **Explain** why the code works — including what breaks without our checks.
6. **Record** any new decisions or changes in [`07_decisions_log.md`](07_decisions_log.md), check off tasks here, and move on.

---

## 2. Target Project Folder Structure

By the end of Phase 8, our repository will look like this clean, layered backend:

```text
library-management-system/
├── AGENTS.md                       # Root rules (decision-recording golden rule)
├── README.md                       # Project overview & quickstart
├── docs/                           # SRS & living specification files (01–09)
├── alembic/                        # Database migrations (created in Phase 2)
│   ├── env.py
│   └── versions/
├── alembic.ini
├── app/
│   ├── __init__.py
│   ├── main.py                     # FastAPI app, router registration, exception handlers
│   ├── core/
│   │   ├── config.py               # Settings loaded from .env (Pydantic BaseSettings)
│   │   ├── database.py             # SQLAlchemy engine, SessionLocal, Base, get_db()
│   │   ├── exceptions.py           # Domain exceptions + standard JSON error handlers
│   │   ├── security.py             # Password hashing + JWT encode/decode (Phase 6)
│   │   └── deps.py                 # Reusable FastAPI dependencies (get_current_user, require_roles)
│   ├── models/                     # SQLAlchemy ORM tables
│   │   ├── user.py
│   │   ├── category.py
│   │   ├── book.py
│   │   ├── member.py
│   │   └── borrow_record.py
│   ├── schemas/                    # Pydantic request & response models
│   │   ├── common.py               # PaginatedResponse, ErrorResponse
│   │   ├── auth.py
│   │   ├── user.py
│   │   ├── category.py
│   │   ├── book.py
│   │   ├── member.py
│   │   ├── borrow.py
│   │   └── report.py
│   ├── services/                   # Business logic & transactions (no HTTP code here)
│   │   ├── auth_service.py
│   │   ├── user_service.py
│   │   ├── category_service.py
│   │   ├── book_service.py
│   │   ├── member_service.py
│   │   ├── borrow_service.py
│   │   └── report_service.py
│   └── api/
│       └── v1/
│           ├── router.py           # Combines all v1 routers under /api/v1
│           ├── health.py
│           ├── auth.py
│           ├── users.py
│           ├── categories.py
│           ├── books.py
│           ├── members.py
│           ├── borrow.py
│           └── reports.py
├── scripts/
│   └── seed.py                     # Bootstrap Admin user + optional --demo sample data
├── tests/                          # Pytest suite (Phase 8, or started incrementally!)
│   ├── conftest.py
│   ├── test_health.py
│   ├── test_auth_and_users.py
│   ├── test_categories_and_books.py
│   ├── test_members.py
│   ├── test_borrow_and_return.py
│   └── test_reports.py
├── .env.example                    # Safe template for env variables (committed)
├── .env                            # Local secrets (GITIGNORED!)
├── .gitignore
├── requirements.txt
├── Dockerfile                      # Phase 8
└── docker-compose.yml              # Phase 8
```

> **Why separate `api/` → `services/` → `models/`?**  
> - `api/` handles HTTP concerns (URLs, query params, status codes).
> - `services/` holds pure business rules & transactions (easy to unit test and reuse).
> - `schemas/` validates JSON inputs and controls exactly what JSON is returned.
> - `models/` defines PostgreSQL tables and constraints.

---

## Phase 1: Environment Setup & First FastAPI App

**Goal:** Run a clean FastAPI server locally with environment configuration and Swagger UI working.  
**Prerequisites:** None.  
**Requirements Covered:** `FR-09` (initial health endpoint without DB check yet), `NFR-10`.

### Concepts to Learn
- Python virtual environments (`venv`) and `requirements.txt`
- What an HTTP server, route, and JSON response are
- Environment variables & `.env` vs `.env.example` (why secrets never go into Git)
- FastAPI's automatic Swagger UI (`/docs`)

### Files to Create
- `.gitignore`, `.env.example`, `.env` (local only), `requirements.txt`
- `app/__init__.py`, `app/core/config.py`, `app/api/v1/health.py`, `app/api/v1/router.py`, `app/main.py`

### Tasks
- [x] Verify Python 3.9+ (`3.9.6` on host) and Docker availability (for PostgreSQL 16 in Phase 2).
- [x] Create and activate a virtual environment (`.venv`).
- [x] Install initial dependencies (`fastapi`, `uvicorn[standard]`, `pydantic-settings`, `sqlalchemy`, `psycopg[binary]`, `alembic`) — recorded in `DEC-017`.
- [x] Create `.gitignore` ignoring `.venv/`, `__pycache__/`, `.env`, `.pytest_cache/`.
- [x] Create `app/core/config.py` loading `APP_NAME`, `DATABASE_URL`, `BORROW_DURATION_DAYS=14`, `FINE_PER_DAY=5.00`, `LIBRARY_TIMEZONE`.
- [x] Create `app/main.py` mounting `/api/v1` and exposing `GET /api/v1/health`.
- [x] Run `uvicorn app.main:app --reload` and verify `GET /api/v1/health` (`200`) and `/docs` (`200`).

### Definition of Done
- `GET /api/v1/health` returns `200` with `{"status": "ok"}`.
- Swagger UI loads cleanly at `/docs`.
- `.env` is ignored by `git status`.

### Common Beginner Pitfalls
- Forgetting to activate `.venv` before running `pip install` or `uvicorn`.
- Committing `.env` with real database passwords to Git.

---

## Phase 2: Database Setup, SQLAlchemy Models & Alembic Migrations

**Goal:** Connect FastAPI to PostgreSQL, define all 5 ORM models with constraints/indexes, and apply the initial Alembic migration.  
**Prerequisites:** Phase 1 complete, local PostgreSQL database created (e.g., `library_db`).  
**Requirements Covered:** `FR-09.1` (real DB connectivity check), `NFR-02`, schema in [`03_database_design.md`](03_database_design.md).

### Concepts to Learn
- Database engine vs session (`SessionLocal`, `get_db()` dependency with `yield`)
- SQLAlchemy 2.x models, relationships (`relationship`), foreign keys, and `CHECK` constraints
- Why Alembic migrations beat `Base.metadata.create_all()`

### Files to Create / Modify
- `app/core/database.py`
- `app/models/__init__.py`, `user.py`, `category.py`, `book.py`, `member.py`, `borrow_record.py`
- `alembic.ini`, `alembic/env.py`, `alembic/versions/0001_initial_schema.py`
- Update `app/api/v1/health.py` to run `SELECT 1` against PostgreSQL
- `scripts/seed.py` (basic sample categories/books/members under `--demo`; Admin seed finalized in Phase 6)

### Tasks
- [x] Create PostgreSQL database `library_db` and `library_test_db` (via `docker-compose.yml` `postgres:16-alpine`).
- [x] Implement `app/core/database.py` with `engine`, `SessionLocal`, `Base` naming conventions, and `get_db()`.
- [x] Define all 5 models matching [`03_database_design.md`](03_database_design.md), including every `UNIQUE`, `FOREIGN KEY ... ON DELETE RESTRICT`, `CHECK` constraint, and index.
- [x] Initialize Alembic and wire `target_metadata = Base.metadata` and `DATABASE_URL` from `app/core/config.py`.
- [x] Generate `0001_initial_schema` (`6fbdb5b3c18e`) migration, inspect every line, and run `alembic upgrade head`.
- [x] Update `GET /api/v1/health` to verify real PostgreSQL connectivity (`200` connected / `503` unreachable).
- [x] Confirm tables and constraints exist in PostgreSQL (`psql \dt` and `CHECK` constraint rejection test) and add `scripts/seed.py --demo`.

### Definition of Done
- `alembic upgrade head` creates all 5 tables cleanly on an empty database.
- `GET /api/v1/health` returns `{"status": "ok", "database": "connected"}`.
- Trying to insert a negative `total_copies` or `available_copies > total_copies` directly in SQL is rejected by PostgreSQL.

### Common Beginner Pitfalls
- Forgetting to import all model modules in `app/models/__init__.py` (causes Alembic `--autogenerate` to generate an empty migration!).
- Using `Float` instead of `Numeric(10, 2)` for `fine_amount`.

### Interview Talking Points
- Difference between application-level validation (Pydantic) and database-level integrity (`CHECK`, `UNIQUE`, `FK`).
- How Alembic safely evolves production schemas without dropping data.

---

## Phase 3: Categories & Book Management

**Goal:** Implement full CRUD, search, filtering, pagination, and standardized error handling for Categories and Books.  
**Prerequisites:** Phase 2 complete.  
**Requirements Covered:** `FR-02`, `FR-03`, `BR-BOOK-01..06`, `BR-CAT-01..02`.

> **Temporary Note Before Phase 6:** Routes work unauthenticated during Phases 3–5 so learners can focus on SQLAlchemy, validation, and transactions first. In **Phase 6**, we lock down every business router with one reusable dependency (`Depends(get_current_user)`). This staged approach is explicitly recorded in `DEC-013` / `07_decisions_log.md`.

### Concepts to Learn
- Request vs Response Pydantic schemas (`BookCreate`, `BookUpdate`, `BookResponse`)
- Custom domain exceptions + FastAPI exception handlers (`error_code`, `message`, `details`)
- Pagination (`offset`/`limit` + `total` count) and `ILIKE` search filters
- Joins / `joinedload` to return `category_name` without N+1 queries
- Safe stock adjustment math (`BR-BOOK-04`)

### Files to Create / Modify
- `app/core/exceptions.py` (standard JSON error handlers + `AppError` subclasses)
- `app/schemas/common.py`, `app/schemas/category.py`, `app/schemas/book.py`
- `app/services/category_service.py`, `app/services/book_service.py`
- `app/api/v1/categories.py`, `app/api/v1/books.py`
- Register routers and exception handlers in `app/api/v1/router.py` and `app/main.py`

### Tasks
- [x] Implement standardized error envelope handlers (for `AppError`, `RequestValidationError`, and fallback `500`).
- [x] Implement `PaginatedResponse[T]` generic schema.
- [x] Build Category CRUD (`POST`, `GET`, `GET /{id}`, `PUT /{id}`, `DELETE /{id}` with `409 CATEGORY_IN_USE` protection).
- [x] Build Book CRUD with ISBN normalization, unique ISBN check, category existence check, `available_copies = total_copies` on creation, and `BR-BOOK-04` update logic.
- [x] Add `search`, `category_id`, `available_only`, `skip`, `limit` query params on `GET /books`.
- [x] Protect `DELETE /books/{id}` against books with borrowing records (`409`).
- [x] Test every endpoint and error case against PostgreSQL (`200`, `201`, `204`, `400`/`404`/`409`/`422`).

### Definition of Done
- Duplicate category names and duplicate ISBNs (even with different hyphens!) return `409`.
- Deleting a category that contains books returns `409`.
- Search by title, author, or ISBN works case-insensitively with accurate `total`.
- Updating `total_copies` correctly updates `available_copies` while respecting borrowed copies.

### Common Beginner Pitfalls
- Returning raw ORM objects with missing `model_config = ConfigDict(from_attributes=True)`.
- Forgetting to rollback the DB session after catching `IntegrityError`.

---

## Phase 4: Member Management

**Goal:** Implement member registration, listing/search, updates, status activation/deactivation, and borrowing history endpoint shell.  
**Prerequisites:** Phase 3 complete.  
**Requirements Covered:** `FR-04`, `BR-MEM-01..04`.

### Concepts to Learn
- `PUT` (update resource details) vs `PATCH` (targeted state transition like `is_active`)
- Soft deactivation (`is_active = false`) vs hard `DELETE`
- Optional unique fields (`email = NULL` allowed for multiple rows in PostgreSQL)

### Files to Create / Modify
- `app/schemas/member.py`
- `app/services/member_service.py`
- `app/api/v1/members.py`
- Register router in `app/api/v1/router.py`

### Tasks
- [x] Implement `POST /members` (lowercased unique email when provided).
- [x] Implement `GET /members` with `search`, `is_active`, `skip`, `limit`.
- [x] Implement `GET /members/{member_id}` (returning `active_borrow_count`).
- [x] Implement `PUT /members/{member_id}` (preserving unique email rule excluding self).
- [x] Implement `PATCH /members/{member_id}/status` (block deactivation if active `BORROWED` records exist — `BR-MEM-02`).
- [x] Prepare `GET /members/{member_id}/borrows` (wired to borrow service in Phase 5).

### Definition of Done
- Two members can both omit `email` (`null`), while two members with the same `email` return `409`.
- Member search and `is_active` filtering return accurate paginated totals.

---

## Phase 5: Book Issue, Return, Fines & Transactions

**Goal:** Build the core heart of the Library Management System — atomic issuing, returning, due dates, derived `OVERDUE` status, and exact `Decimal` fine calculation.  
**Prerequisites:** Phase 4 complete.  
**Requirements Covered:** `FR-05`, `FR-06`, `FR-04.7`, `BR-ISS-01..06`, `BR-RET-01..05`, `BR-FIN-01..04`.

> **Temporary Note for `issued_by` Before Phase 6:** Until JWT authentication is wired in Phase 6, seed one temporary staff user in `scripts/seed.py` and use a temporary `get_current_issuer_id()` dependency that resolves that user (clearly marked with `# TODO(Phase 6): replace with JWT current_user`). This avoids putting a fake `issued_by` field in the public API schema!

### Concepts to Learn
- Database **transactions** (single commit across multiple writes, rollback on any error)
- **Row-level locking** (`SELECT ... FOR UPDATE`) to prevent double-issuing the last copy
- Lock ordering (always lock in a consistent order to prevent deadlocks)
- Exact money calculations with Python `Decimal`
- Derived fields (`display_status = "OVERDUE"`, `overdue_days`, `is_overdue`) without cron jobs
- SQL joins across `borrow_records`, `books`, `members`, and `users`

### Files to Create / Modify
- `app/schemas/borrow.py`
- `app/services/borrow_service.py` (including pure helper `calculate_overdue_and_fine(due_date, reference_date, fine_per_day)`)
- `app/api/v1/borrow.py`
- Wire `GET /members/{member_id}/borrows` in `app/api/v1/members.py`
- Register router in `app/api/v1/router.py`

### Tasks
- [x] Write a pure, easily testable helper function `calculate_overdue_and_fine()` using `Decimal` (`BR-FIN-01..04`).
- [x] Implement `issue_book()` using `with_for_update()` on the `books` row: check member active, check `available_copies >= 1`, decrement stock, insert `borrow_records` with `due_date = issue_date + 14 days`, commit once.
- [x] Implement `return_book()` using `with_for_update()` on `borrow_records` then `books`: reject if already `RETURNED`, record `return_date`, compute `fine_amount`, set `status = 'RETURNED'`, increment stock, commit once.
- [x] Implement `GET /borrow/records` with filters (`member_id`, `book_id`, `status` incl. derived `OVERDUE`, `overdue_only`, `skip`, `limit`).
- [x] Implement `GET /borrow/records/{record_id}` and wire `GET /members/{member_id}/borrows`.
- [x] Enforce `MAX_BORROWS_PER_MEMBER` and `DUPLICATE_ACTIVE_BORROW` on issue (`DEC-020`, `DEC-021`).
- [x] Add `scripts/seed.py --staff` bootstrap librarian and `get_current_issuer_id()` dependency (`DEC-022`).
- [x] Verify member deactivation (`PATCH /members/{id}/status`) now blocks members with active borrows (`BR-MEM-02`).
- [x] Verify book deletion (`DELETE /books/{id}`) now blocks books with borrow records (`BR-BOOK-05`).
- [x] Test issuing the last copy twice, returning the same record twice, and an artificially overdue record (update `due_date` in SQL to verify `OVERDUE` and ₹5/day fine!).

### Definition of Done
- Issuing decrements `available_copies` by 1 and sets `due_date = issue_date + 14 days`.
- Issuing when `available_copies == 0` or member is inactive returns `400`.
- Returning increments `available_copies` by 1 and computes exact ₹5/day fine when overdue.
- Returning the same record a second time returns `400 ALREADY_RETURNED` and does NOT change stock.

### Common Beginner Pitfalls
- Calling `db.commit()` inside helper functions instead of once at the end of the transaction.
- Using `float` (`5.0`) instead of `Decimal("5.00")` for fine math.
- Checking `status == 'OVERDUE'` in the DB query directly instead of `status == 'BORROWED' AND due_date < today`.

### Interview Talking Points
- How database transactions and `SELECT ... FOR UPDATE` prevent race conditions in inventory systems.
- Why storing `status = 'BORROWED'` and deriving `OVERDUE` on read avoids stale data and cron complexity.

---

## Phase 6: Authentication, JWT & Role-Based Access Control (RBAC)

**Goal:** Secure the entire API with hashed passwords, JWT login, active-user enforcement, and `ADMIN` vs `LIBRARIAN` permissions.  
**Prerequisites:** Phase 5 complete.  
**Requirements Covered:** `FR-01`, `FR-08`, `BR-AUTH-01..05`, `NFR-01`.

### Concepts to Learn
- Password hashing (salted slow hash via `bcrypt` / `pwdlib`) vs encryption (why you never decrypt passwords)
- How JWT works (`header.payload.signature`, `sub`, `role`, `exp`) — signed, NOT encrypted!
- Authentication (`401` — who are you?) vs Authorization (`403` — are you allowed?)
- FastAPI `Depends()` chains: `get_current_user` → `require_roles("ADMIN")`

### Files to Create / Modify
- `app/core/security.py` (`hash_password`, `verify_password`, `create_access_token`, `decode_access_token`)
- `app/core/deps.py` (`get_current_user`, `require_roles`)
- `app/schemas/auth.py`, `app/schemas/user.py`
- `app/services/auth_service.py`, `app/services/user_service.py`
- `app/api/v1/auth.py`, `app/api/v1/users.py`
- Update `scripts/seed.py` to bootstrap the initial `ADMIN` user from `.env` (`ADMIN_USERNAME`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`)
- Remove temporary Phase 5 `get_current_issuer_id()` and protect all routers (`categories`, `books`, `members`, `borrow`, `reports`, `users`)

### Tasks
- [x] Decide and log in `07_decisions_log.md`: JWT library (`PyJWT` vs `python-jose`), password hashing library, token expiry duration, and Swagger Authorize format (JSON vs OAuth2 form) — **`DEC-023`**.
- [x] Add `JWT_SECRET_KEY`, `JWT_ALGORITHM="HS256"`, `ACCESS_TOKEN_EXPIRE_MINUTES` to `app/core/config.py` and `.env.example`.
- [x] Implement `app/core/security.py` and `app/core/deps.py` (always re-fetch user from DB and check `is_active`!).
- [x] Implement `POST /auth/login` (generic `401` for wrong username or password), `POST /auth/token` (Swagger), and `GET /auth/me`.
- [x] Implement `ADMIN`-only user management: `POST /users`, `GET /users`, `PATCH /users/{user_id}/status` (with `CANNOT_DEACTIVATE_SELF`).
- [x] Wire `Depends(get_current_user)` onto every protected router and replace the temporary issuer ID in `borrow.py` with `current_user.id`.
- [x] Seed the initial `ADMIN` user via `scripts/seed.py --admin` / `--demo`, log in, create a `LIBRARIAN` account, and verify `LIBRARIAN` gets `403` on `/users`.

### Definition of Done
- Calling `/books` without a token returns `401`.
- Deactivated users cannot log in and their old tokens return `401`.
- `LIBRARIAN` can use books/members/borrow/reports but gets `403` on `/users`.
- `ADMIN` cannot deactivate themselves (`400 CANNOT_DEACTIVATE_SELF`).
- `password_hash` never appears in any API response or log.

### Interview Talking Points
- Difference between `401 Unauthorized` and `403 Forbidden`.
- Why JWT payloads are base64-encoded (readable!), so never put sensitive secrets in a JWT.
- Why we still check `is_active` against the database on protected requests.

---

## Phase 7: Reports & Library Statistics

**Goal:** Build SQL aggregation and join-based reporting endpoints.  
**Prerequisites:** Phase 6 complete.  
**Requirements Covered:** `FR-07`, `BR-RPT-01..04`.

### Concepts to Learn
- SQL aggregations (`COUNT`, `SUM`, `COALESCE`) directly in PostgreSQL instead of looping over all rows in Python
- `GROUP BY`, `ORDER BY`, and `LIMIT` for top-N analytics queries
- Consistency checks between ledger counts (`borrow_records`) and inventory counts (`books`)

### Files to Create / Modify
- `app/schemas/report.py`
- `app/services/report_service.py`
- `app/api/v1/reports.py`
- Register router in `app/api/v1/router.py`

### Tasks
- [x] Implement `GET /reports/dashboard` using single clean aggregate queries (`COALESCE(..., 0)` so empty tables return `0`, not `NULL`).
- [x] Implement `GET /reports/overdue` ordered by oldest `due_date` first, returning `overdue_days` and `estimated_fine`.
- [x] Implement `GET /reports/most-borrowed` using `JOIN` + `GROUP BY` + `ORDER BY COUNT DESC` + `LIMIT` (tie-break `DEC-024`).
- [x] Cross-check that `borrowed_copies` on `/reports/dashboard` equals the count of active `BORROWED` rows in `borrow_records`.

### Definition of Done
- All three report endpoints work with both an empty database (zeros/empty lists, no `500` errors!) and seeded data.
- `most-borrowed` correctly orders books with ties handled deterministically.

---

## Phase 8: Automated Testing, Hardening, Docker & Deployment

**Goal:** Lock in correctness with automated Pytest tests, finalize documentation, containerize with Docker Compose, and prepare for GitHub/deployment.  
**Prerequisites:** Phase 7 complete.  
**Requirements Covered:** `NFR-08`, `NFR-09`, `NFR-10`, full test matrix in [`08_testing_strategy.md`](08_testing_strategy.md).

### Concepts to Learn
- Test isolation (separate `library_test_db` + transaction rollback / cleanup fixtures)
- FastAPI `TestClient` and `app.dependency_overrides[get_db]`
- Unit tests vs API integration tests
- Dockerfiles, `docker-compose.yml`, and running Alembic migrations cleanly on container start

### Files to Create / Modify
- `tests/conftest.py` and test modules listed in [`08_testing_strategy.md`](08_testing_strategy.md)
- `Dockerfile`, `docker-compose.yml`, `.dockerignore`
- Update `README.md` with complete local setup, Docker setup, test commands, and example screenshots/workflows

### Tasks
- [x] Configure Pytest and isolated PostgreSQL test database (never run tests against dev/prod DB!) — `DEC-026`.
- [x] Write unit tests for `calculate_overdue_and_fine()`, ISBN normalization, and stock update math.
- [x] Write integration tests covering auth, RBAC, CRUD, borrowing, returning, fines, duplicate returns, and reports (see [`08_testing_strategy.md`](08_testing_strategy.md)).
- [x] Add basic structured logging middleware/handlers (no passwords or tokens logged).
- [x] Create `Dockerfile` and `docker-compose.yml` running `postgres` + `api` (with healthcheck) — `DEC-025`.
- [x] Verify clean startup from scratch (`docker compose up --build`, run Alembic migrations, seed Admin, pass full Swagger walkthrough).
- [x] Update `README.md` with final setup instructions and commit/push to GitHub.

### Definition of Done
- `pytest` passes 100% cleanly against `library_test_db`.
- Fresh Docker Compose environment starts, migrates, seeds, and serves `/docs` cleanly.
- All specs in `docs/` match the final running application with zero drift.


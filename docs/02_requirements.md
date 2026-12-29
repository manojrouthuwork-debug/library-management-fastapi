# 02 — Functional & Non-Functional Requirements Specification

**Document Version:** 1.0  
**Status:** Approved Baseline  
**Related Documents:** [`03_database_design.md`](03_database_design.md), [`04_api_specification.md`](04_api_specification.md), [`05_business_rules.md`](05_business_rules.md)

---

## 1. Functional Requirements

Each requirement has a unique ID (`FR-XX`), priority (`MUST` for v1 MVP), description, and testable acceptance criteria.

### FR-01: Authentication (`MUST`)

Users (Admins and Librarians) must securely authenticate to access the API.

- `FR-01.1` Users can log in with username and password to receive a signed JWT access token.
- `FR-01.2` Passwords must be stored as salted cryptographic hashes — never in plaintext.
- `FR-01.3` Inactive users (`is_active = false`) must not be able to log in or use previously issued tokens.
- `FR-01.4` All business endpoints require a valid `Authorization: Bearer <token>` header (except `POST /auth/login`, `POST /auth/token`, and `GET /health`).
- `FR-01.5` Authenticated users can inspect their own profile via `GET /auth/me`.
- `FR-01.6` Invalid credentials return `401 Unauthorized` without revealing whether the username or password was wrong.

### FR-02: Book Management (`MUST`)

Librarians and Admins must manage the book catalog and copy inventory.

- `FR-02.1` Create a new book linked to an existing category with unique ISBN, `total_copies >= 0`, and initial `available_copies = total_copies`.
- `FR-02.2` List books with pagination (`skip`, `limit`), keyword search (`title`, `author`, or `isbn` — case-insensitive), optional `category_id`, and optional `available_only` filter.
- `FR-02.3` Retrieve full details for a single book by `book_id` (including category name).
- `FR-02.4` Update book details (`title`, `author`, `isbn`, `category_id`, `total_copies`), safely preserving borrowed-copy consistency.
- `FR-02.5` Delete a book **only** if it has no borrowing records (neither active `BORROWED` nor historical `RETURNED` records, enforced via `ON DELETE RESTRICT` to preserve library history and reports). See `BR-BOOK-05` in [`05_business_rules.md`](05_business_rules.md) and `DEC-010` in [`07_decisions_log.md`](07_decisions_log.md).

### FR-03: Category Management (`MUST`)

Books are organized into categories.

- `FR-03.1` Create a category with a unique `name` and optional `description`.
- `FR-03.2` List all categories (with pagination and optional book count) and view a single category by `category_id`.
- `FR-03.3` Update a category's name and/or description (preserving uniqueness).
- `FR-03.4` Prevent deleting a category that still has one or more books assigned to it (`409 Conflict`).

### FR-04: Member Management (`MUST`)

Library members (students/patrons) are managed as records without login access in v1.

- `FR-04.1` Register a new member with `name`, optional unique `email`, optional `phone`, and `is_active = true`.
- `FR-04.2` List members with pagination, search (`name`, `email`, or `phone`), and optional `is_active` filter.
- `FR-04.3` View a single member's details by `member_id`.
- `FR-04.4` Update member details (`name`, `email`, `phone`).
- `FR-04.5` Activate or deactivate a member via a dedicated status endpoint (`PATCH /members/{member_id}/status`).
- `FR-04.6` Prevent deactivating a member who currently has active (`BORROWED`) books.
- `FR-04.7` View a member's complete borrowing history (with book title/author and derived status) via `GET /members/{member_id}/borrows` (and filterable on `GET /borrow/records?member_id=...`).

### FR-05: Book Issue Management (`MUST`)

Issuing books creates a borrow record and updates inventory atomically.

- `FR-05.1` Issue one available copy of a book to an active member.
- `FR-05.2` Verify the book exists and has `available_copies >= 1`; otherwise reject with `400 Bad Request`.
- `FR-05.3` Verify the member exists and has `is_active = true`; otherwise reject with `400 Bad Request`.
- `FR-05.4` Derive `issued_by` from the authenticated user's JWT (never trust a client-sent user ID).
- `FR-05.5` Set `issue_date` to the current library date (server-side) and `due_date = issue_date + 14 days` by default.
- `FR-05.6` Decrement `available_copies` by `1` and insert the `borrow_records` row inside a **single database transaction** with row-level locking.
- `FR-05.7` Reject issue when the member already has **5 or more** active (`BORROWED`) records (`MAX_BORROWS_EXCEEDED`, configurable via `MAX_BORROWS_PER_MEMBER`, default `5` — see `DEC-020`).
- `FR-05.8` Reject issue when the member already has an active (`BORROWED`) record for the same `book_id` (`DUPLICATE_ACTIVE_BORROW`, see `DEC-021`).

### FR-06: Book Return Management (`MUST`)

Returning books closes the borrow record, computes fines, and restores inventory atomically.

- `FR-06.1` Return a book by its `record_id`.
- `FR-06.2` Reject returning a record that does not exist (`404 Not Found`) or is already `RETURNED` (`400 Bad Request` / `409 Conflict` — standardized as `400` in [`04_api_specification.md`](04_api_specification.md) per spec).
- `FR-06.3` Record `return_date` as the current server date.
- `FR-06.4` Calculate `overdue_days = max(0, (return_date - due_date).days)` and `fine_amount = overdue_days × ₹5.00`.
- `FR-06.5` Update record `status = "RETURNED"` and increment book `available_copies` by `1` inside a **single database transaction** with row-level locking.

### FR-07: Reports & Statistics (`MUST`)

Provide read-only summaries for library operations.

- `FR-07.1` Dashboard summary (`GET /reports/dashboard`): total book titles, total copies, total available copies, total borrowed copies, total registered members, active members, currently overdue record count, and total accrued/recorded fines.
- `FR-07.2` Overdue report (`GET /reports/overdue`): list of active `BORROWED` records whose `due_date < today`, including member info, book info, `overdue_days`, and `estimated_fine`.
- `FR-07.3` Most-borrowed books report (`GET /reports/most-borrowed`): ranked list of books ordered by total borrow record count (configurable `limit`, default `10`).

### FR-08: User Management & Role-Based Access Control (`MUST`)

Support two application user roles: `ADMIN` and `LIBRARIAN`.

- `FR-08.1` Only `ADMIN` can create, list, or activate/deactivate application users (`/users`).
- `FR-08.2` `ADMIN` can perform all library operations that `LIBRARIAN` can perform.
- `FR-08.3` `LIBRARIAN` can manage categories, books, members, borrowing/returns, and view reports, but receives `403 Forbidden` on `/users` endpoints.
- `FR-08.4` An initial `ADMIN` account must be bootstrap-able via a seed script / CLI command reading credentials from environment variables (never hardcoded in source control).
- `FR-08.5` An `ADMIN` cannot deactivate their own currently authenticated account (prevents accidental lockout).

### FR-09: System Health Check (`MUST`)

- `FR-09.1` Expose `GET /api/v1/health` (unauthenticated) returning API status and database connectivity status so Docker, deployment checks, and learners can verify Phase 1 & Phase 2 setup immediately.

---

## 2. Role Permission Matrix

| Capability | Unauthenticated | `LIBRARIAN` | `ADMIN` |
| :--- | :---: | :---: | :---: |
| Health check (`GET /health`) | Yes | Yes | Yes |
| Login (`POST /auth/login`) | Yes | Yes | Yes |
| Own profile (`GET /auth/me`) | No (`401`) | Yes | Yes |
| Manage application users (`/users`) | No (`401`) | No (`403`) | Yes |
| Manage categories (`/categories`) | No (`401`) | Yes | Yes |
| Manage books (`/books`) | No (`401`) | Yes | Yes |
| Manage members (`/members`) | No (`401`) | Yes | Yes |
| Issue & return books (`/borrow/*`) | No (`401`) | Yes | Yes |
| View borrowing records (`/borrow/records`) | No (`401`) | Yes | Yes |
| View reports (`/reports/*`) | No (`401`) | Yes | Yes |

---

## 3. Non-Functional Requirements

| ID | Category | Requirement |
| :--- | :--- | :--- |
| **NFR-01** | Security | Passwords hashed with strong adaptive algorithm (bcrypt/Argon2). Secrets (`DATABASE_URL`, `JWT_SECRET_KEY`) loaded from environment variables (`.env`, gitignored). No raw SQL string concatenation. |
| **NFR-02** | Data Integrity | Critical invariants enforced in **both** application code and PostgreSQL constraints (`UNIQUE`, `FOREIGN KEY`, `CHECK`). |
| **NFR-03** | Concurrency & Atomicity | Issuing and returning books execute in single transactions with row-level locking (`SELECT ... FOR UPDATE`) to prevent race conditions (e.g., two librarians issuing the last copy simultaneously). |
| **NFR-04** | Performance | Appropriate B-tree indexes on search and join columns (`isbn`, `title`, `email`, `member_id`, `book_id`, `status`). List endpoints are paginated (default `limit=20`, max `limit=100`). |
| **NFR-05** | Maintainability | Clean layered structure separating routes (`api`), validation (`schemas`), business logic (`services`), ORM models (`models`), and config (`core`). |
| **NFR-06** | API Usability | Every endpoint exposes clear OpenAPI/Swagger metadata (summary, status codes, Pydantic schemas) at `/docs` and `/redoc`. |
| **NFR-07** | Error Handling | Consistent JSON error envelope across domain errors, auth errors, validation errors, and unexpected `500` errors (no leaked stack traces or secrets in API responses). |
| **NFR-08** | Testability | Core business logic and all critical API endpoints are covered by automated Pytest tests running against an isolated test database. |
| **NFR-09** | Observability | Structured basic logging for startup, auth failures, issue/return transactions, and unhandled exceptions (never logging passwords or JWT tokens). |
| **NFR-10** | Portability | Configuration via environment variables (`.env.example` committed) and reproducible runtime via `requirements.txt` / Docker (Phase 8). |

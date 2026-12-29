# 03 — Database Design Specification

**Database Engine:** PostgreSQL  
**ORM:** SQLAlchemy 2.x  
**Migrations:** Alembic  
**Document Version:** 1.0  
**Status:** Approved Baseline  
**Related Decisions:** `DEC-002`, `DEC-008`, `DEC-009`, `DEC-010`, `DEC-012`, `DEC-016` in [`07_decisions_log.md`](07_decisions_log.md)

---

## 1. Entity-Relationship Diagram

```mermaid
erDiagram
    USERS ||--o{ BORROW_RECORDS : issues
    MEMBERS ||--o{ BORROW_RECORDS : borrows
    BOOKS ||--o{ BORROW_RECORDS : tracked_in
    CATEGORIES ||--o{ BOOKS : classifies

    USERS {
        int id PK
        varchar username UK
        varchar email UK
        varchar password_hash
        varchar role
        boolean is_active
        timestamptz created_at
    }

    CATEGORIES {
        int id PK
        varchar name UK
        text description
        timestamptz created_at
    }

    BOOKS {
        int id PK
        varchar title
        varchar author
        varchar isbn UK
        int category_id FK
        int total_copies
        int available_copies
        timestamptz created_at
    }

    MEMBERS {
        int id PK
        varchar name
        varchar email UK
        varchar phone
        boolean is_active
        timestamptz created_at
    }

    BORROW_RECORDS {
        int id PK
        int book_id FK
        int member_id FK
        int issued_by FK
        date issue_date
        date due_date
        date return_date
        numeric fine_amount
        varchar status
        timestamptz created_at
    }
```

---

## 2. Table Definitions

All timestamps use `TIMESTAMPTZ` (timezone-aware UTC timestamps) with server default `now()`. Primary keys are auto-incrementing `INTEGER` identity/serial columns.

### 2.1 `users`

Stores authenticated application operators (`ADMIN` and `LIBRARIAN`). Members do **not** live in this table in v1.

| Column | PostgreSQL Type | Nullable | Default | Constraints / Notes |
| :--- | :--- | :---: | :--- | :--- |
| `id` | `INTEGER` | No | Auto | `PRIMARY KEY` |
| `username` | `VARCHAR(100)` | No | — | `UNIQUE`, trimmed/lowercased convention |
| `email` | `VARCHAR(255)` | No | — | `UNIQUE`, lowercased convention |
| `password_hash` | `VARCHAR(255)` | No | — | Salted hash only; never returned in API responses |
| `role` | `VARCHAR(20)` | No | `'LIBRARIAN'` | `CHECK (role IN ('ADMIN', 'LIBRARIAN'))` |
| `is_active` | `BOOLEAN` | No | `TRUE` | Used to disable access without deleting history |
| `created_at` | `TIMESTAMPTZ` | No | `now()` | Audit timestamp |

### 2.2 `categories`

Classifies books into logical subjects (e.g., *Computer Science*, *Fiction*, *Mathematics*).

| Column | PostgreSQL Type | Nullable | Default | Constraints / Notes |
| :--- | :--- | :---: | :--- | :--- |
| `id` | `INTEGER` | No | Auto | `PRIMARY KEY` |
| `name` | `VARCHAR(100)` | No | — | `UNIQUE` |
| `description` | `TEXT` | Yes | `NULL` | Optional category summary |
| `created_at` | `TIMESTAMPTZ` | No | `now()` | Audit timestamp |

### 2.3 `books`

Tracks book metadata and **copy-level inventory counts** at the title level.

| Column | PostgreSQL Type | Nullable | Default | Constraints / Notes |
| :--- | :--- | :---: | :--- | :--- |
| `id` | `INTEGER` | No | Auto | `PRIMARY KEY` |
| `title` | `VARCHAR(255)` | No | — | Indexed for search |
| `author` | `VARCHAR(255)` | No | — | Indexed for search |
| `isbn` | `VARCHAR(20)` | No | — | `UNIQUE`, indexed (store normalized without spaces/hyphens or consistent format — see note below) |
| `category_id` | `INTEGER` | No | — | `FOREIGN KEY REFERENCES categories(id) ON DELETE RESTRICT` |
| `total_copies` | `INTEGER` | No | — | `CHECK (total_copies >= 0)` |
| `available_copies` | `INTEGER` | No | — | `CHECK (available_copies >= 0 AND available_copies <= total_copies)` |
| `created_at` | `TIMESTAMPTZ` | No | `now()` | Audit timestamp |

> **Inventory Concept for Learners:**  
> If the library owns 5 copies of *Python Programming* and 2 are currently lent out:
> - `total_copies = 5`
> - `available_copies = 3`
> - Currently borrowed copies = `total_copies - available_copies = 2`  
> The `CHECK (available_copies >= 0 AND available_copies <= total_copies)` constraint makes PostgreSQL itself refuse impossible stock states even if application code has a bug!

> **ISBN Normalization:** Strip spaces and hyphens on input (e.g., `978-0-13-468599-1` → `9780134685991`) so the same ISBN cannot be entered twice with different formatting. (See `DEC-016` in [`07_decisions_log.md`](07_decisions_log.md).)

### 2.4 `members`

Stores student/patron records who can borrow books.

| Column | PostgreSQL Type | Nullable | Default | Constraints / Notes |
| :--- | :--- | :---: | :--- | :--- |
| `id` | `INTEGER` | No | Auto | `PRIMARY KEY` |
| `name` | `VARCHAR(150)` | No | — | Indexed for search |
| `email` | `VARCHAR(255)` | Yes | `NULL` | `UNIQUE` (in PostgreSQL, multiple `NULL`s are allowed in a `UNIQUE` column) |
| `phone` | `VARCHAR(20)` | Yes | `NULL` | Optional contact number |
| `is_active` | `BOOLEAN` | No | `TRUE` | Inactive members cannot borrow books |
| `created_at` | `TIMESTAMPTZ` | No | `now()` | Audit timestamp |

### 2.5 `borrow_records`

Immutable-ish transaction ledger recording every book issue and its eventual return.

| Column | PostgreSQL Type | Nullable | Default | Constraints / Notes |
| :--- | :--- | :---: | :--- | :--- |
| `id` | `INTEGER` | No | Auto | `PRIMARY KEY` |
| `book_id` | `INTEGER` | No | — | `FOREIGN KEY REFERENCES books(id) ON DELETE RESTRICT` |
| `member_id` | `INTEGER` | No | — | `FOREIGN KEY REFERENCES members(id) ON DELETE RESTRICT` |
| `issued_by` | `INTEGER` | No | — | `FOREIGN KEY REFERENCES users(id) ON DELETE RESTRICT` |
| `issue_date` | `DATE` | No | — | Server date when issued |
| `due_date` | `DATE` | No | — | Default `issue_date + 14 days`; `CHECK (due_date >= issue_date)` |
| `return_date` | `DATE` | Yes | `NULL` | Populated on return; `CHECK (return_date IS NULL OR return_date >= issue_date)` |
| `fine_amount` | `NUMERIC(10, 2)` | No | `0.00` | `CHECK (fine_amount >= 0)`; never use `FLOAT` for money! |
| `status` | `VARCHAR(20)` | No | `'BORROWED'` | `CHECK (status IN ('BORROWED', 'RETURNED'))` — see Derived `OVERDUE` note |
| `created_at` | `TIMESTAMPTZ` | No | `now()` | Audit timestamp |

> **Why `NUMERIC(10, 2)` instead of `FLOAT`?** Floating-point math causes rounding errors like `0.1 + 0.2 = 0.30000000000000004`. Money must always use exact decimal arithmetic (`NUMERIC` in PostgreSQL, `Decimal` in Python).

> **Stored Status vs Derived `OVERDUE` Status:**  
> In the database, `status` stores only the persisted workflow state: `'BORROWED'` or `'RETURNED'`.  
> When an API response is serialized (or queried for overdue reports), any record where `status == 'BORROWED'` AND `due_date < current_date` is dynamically exposed as effective/display status **`OVERDUE`** (with `is_overdue = true`).  
> **Why?** No fragile nightly cron job is needed, and the API can never show stale overdue statuses! (See `DEC-008` in [`07_decisions_log.md`](07_decisions_log.md).)

> **Consistency Check Constraint:** Optionally add `CHECK ((status = 'BORROWED' AND return_date IS NULL) OR (status = 'RETURNED' AND return_date IS NOT NULL))` so a record can never be marked `RETURNED` without a `return_date` or vice versa.

---

## 3. Foreign Key & Deletion Strategy

All foreign keys use **`ON DELETE RESTRICT`** so historical audit integrity is never accidentally wiped out:

| Relationship | On Delete Behavior | Reason |
| :--- | :--- | :--- |
| `books.category_id` → `categories.id` | `RESTRICT` | Cannot delete a category that still has books (`409 Conflict`). |
| `borrow_records.book_id` → `books.id` | `RESTRICT` | Cannot delete a book that has borrowing records (preserves library history & reports). See `BR-BOOK-05`. |
| `borrow_records.member_id` → `members.id` | `RESTRICT` | Members are deactivated (`is_active = false`), not deleted, preserving borrowing history. |
| `borrow_records.issued_by` → `users.id` | `RESTRICT` | Staff users are deactivated (`is_active = false`), not deleted, preserving audit trail. |

---

## 4. Index Strategy

| Table | Index | Columns | Purpose |
| :--- | :--- | :--- | :--- |
| `users` | `uq_users_username` | `username` | Fast login lookup + uniqueness |
| `users` | `uq_users_email` | `email` | Uniqueness |
| `categories` | `uq_categories_name` | `name` | Uniqueness |
| `books` | `uq_books_isbn` | `isbn` | Fast ISBN lookup + uniqueness |
| `books` | `ix_books_title` | `title` | Title search & sorting |
| `books` | `ix_books_author` | `author` | Author search |
| `books` | `ix_books_category_id` | `category_id` | Filter books by category / join speed |
| `members` | `uq_members_email` | `email` | Uniqueness + lookup |
| `members` | `ix_members_name` | `name` | Member search |
| `borrow_records` | `ix_borrow_records_member_id` | `member_id` | Member borrowing history & active check |
| `borrow_records` | `ix_borrow_records_book_id` | `book_id` | Most-borrowed aggregation & active check |
| `borrow_records` | `ix_borrow_records_status` | `status` | Active borrows filtering |
| `borrow_records` | `ix_borrow_records_status_due_date` | `(status, due_date)` | Fast overdue report query |

> Note: PostgreSQL automatically creates B-tree indexes for `PRIMARY KEY` and `UNIQUE` constraints; we list them above for clarity. For `ILIKE '%term%'` substring searches on very large catalogs (100k+ books), a future v2 improvement could add `pg_trgm` GIN indexes — not needed for v1 scale.

---

## 5. Seed Data Plan (Local Development)

To make learning and Swagger testing effortless, create a reusable seed script (`scripts/seed.py`) in Phase 2/6:

1. **Bootstrap Admin User** (reads `ADMIN_USERNAME`, `ADMIN_EMAIL`, `ADMIN_PASSWORD` from `.env`; idempotent — skips if user already exists).
2. **Sample Categories** (optional `--demo` flag): *Computer Science*, *Fiction*, *Mathematics*, *History*, *Science*.
3. **Sample Books** (optional `--demo` flag): 8–10 realistic titles with varied `total_copies` (e.g., 1, 3, 5) to test availability rules.
4. **Sample Members** (optional `--demo` flag): 3–5 students (at least 1 inactive member to test issuing rejection).

Never run demo data seeding automatically in production or commit real passwords to Git.

---

## 6. Migration Rules (Alembic)

- `Base.metadata.create_all()` must **not** be used in application startup for production/dev PostgreSQL databases. All schema changes go through Alembic migrations (`alembic revision --autogenerate -m "..."` → inspect generated file → `alembic upgrade head`).
- Always **review autogenerated migrations** before running them — Alembic sometimes misses naming conventions or custom `CHECK` constraints unless explicitly defined on SQLAlchemy models (`__table_args__`).
- Commit every migration file under `alembic/versions/` to Git.
- Test both `upgrade head` and (on a throwaway local DB) `downgrade -1` so rollbacks stay verified.

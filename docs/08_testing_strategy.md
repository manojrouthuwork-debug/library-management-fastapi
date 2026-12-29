# 08 — Testing & Verification Strategy

**Test Framework:** Pytest + FastAPI `TestClient`  
**Test Database:** Isolated PostgreSQL database (e.g., `library_test_db`)  
**Document Version:** 1.0  
**Status:** Approved Baseline  
**Related Documents:** [`02_requirements.md`](02_requirements.md), [`04_api_specification.md`](04_api_specification.md), [`05_business_rules.md`](05_business_rules.md)

---

## 1. Testing Principles

1. **Test against PostgreSQL, not SQLite.** SQLite behaves differently for `CHECK` constraints, `NUMERIC` precision, and `SELECT ... FOR UPDATE` row locks. Use a dedicated `library_test_db` so tests verify real behavior.
2. **Complete isolation.** Each test starts from a clean state using **`TRUNCATE ... RESTART IDENTITY CASCADE`** after every test (`DEC-026`) because issue/return services call real `commit()` — a single rolled-back outer transaction is not enough.
3. **Test business rules, not just `200 OK`.** Every critical `BR-*` rule must have at least one positive test and one negative/edge-case test.
4. **Never hit production/dev DB.** `tests/conftest.py` must read `TEST_DATABASE_URL` and refuse to run if it matches `DATABASE_URL` accidentally.

---

## 2. Test Layers

| Layer | Folder / Files | Purpose |
| :--- | :--- | :--- |
| **Unit Tests** | `tests/test_unit_rules.py` | Pure functions: fine calculation (`calculate_overdue_and_fine`), ISBN normalization, password hashing/verification, JWT encode/decode. |
| **API Integration Tests** | `tests/test_health.py`, `test_auth_and_users.py`, `test_categories_and_books.py`, `test_members.py`, `test_borrow_and_return.py`, `test_reports.py` | End-to-end HTTP requests through FastAPI → Services → PostgreSQL verifying status codes, JSON shapes, DB state, and RBAC. |
| **Manual Swagger Walkthrough** | `/docs` | Interactive verification done at the end of each phase (Phases 1–7). |

---

## 3. Planned Pytest Fixtures (`tests/conftest.py`)

- `test_engine` (session scope): Connects to `TEST_DATABASE_URL`, temporarily sets `DATABASE_URL` for Alembic (because `alembic/env.py` reads app settings), runs `alembic upgrade head` once per session.
- `db_session` (function scope): Opens a transaction + session, yields it, and rolls back after each test.
- `client` (function scope): `TestClient(app)` with `app.dependency_overrides[get_db]` wired to `db_session`.
- `admin_user` & `admin_headers`: Seeded `ADMIN` + valid `Authorization: Bearer ...` header.
- `librarian_user` & `librarian_headers`: Seeded `LIBRARIAN` + valid `Authorization: Bearer ...` header.
- `sample_category`, `sample_book`, `sample_member`: Factory/helper fixtures for readable test setup.

> **Important Note on Transactions & `with_for_update()`:** For concurrency tests (e.g., two threads racing on the last book copy), use a dedicated test fixture that commits real transactions and cleans up tables afterward instead of sharing a single rolled-back test session.

---

## 4. Minimum Automated Test Matrix

### Health & Auth (`FR-01`, `FR-08`, `FR-09`)
- [ ] `GET /api/v1/health` returns `200` with `database: "connected"`.
- [ ] Valid `ADMIN` and `LIBRARIAN` login returns `200` + JWT token via `POST /auth/login` and via `POST /auth/token`; `password_hash` omitted.
- [ ] Wrong username and wrong password return identical generic `401 INVALID_CREDENTIALS`.
- [ ] Inactive user cannot log in (`401`) and previously issued token is rejected (`401`).
- [ ] Accessing `/api/v1/books` without token returns `401`.
- [ ] `LIBRARIAN` calling `POST /api/v1/users` or `GET /api/v1/users` returns `403`.
- [ ] `ADMIN` creating a new `LIBRARIAN` returns `201`; duplicate username/email returns `409`.
- [ ] `ADMIN` trying to deactivate self returns `400 CANNOT_DEACTIVATE_SELF`.

### Categories & Books (`FR-02`, `FR-03`)
- [ ] Create, list, retrieve, update, and delete category succeed when unused.
- [ ] Duplicate category name returns `409`.
- [ ] Deleting category with books returns `409 CATEGORY_IN_USE`.
- [ ] Creating book normalizes ISBN and sets `available_copies == total_copies`.
- [ ] Duplicate ISBN (with different hyphens/spaces) returns `409 ISBN_EXISTS`.
- [ ] Creating book with non-existent `category_id` returns `404`.
- [ ] Creating book with negative `total_copies` returns `422`.
- [ ] Updating `total_copies` up/down when copies are borrowed preserves `borrowed_copies` accurately (`BR-BOOK-04`).
- [ ] Updating `total_copies` below currently borrowed count returns `400 TOTAL_COPIES_BELOW_BORROWED`.
- [ ] Deleting a book with active or historical borrow records returns `409`.
- [ ] Search by title/author/ISBN, `category_id`, `available_only`, and pagination return accurate `total`.

### Members (`FR-04`)
- [ ] Register member with unique email (`201`); duplicate email (`409`).
- [ ] Multiple members with `email = null` succeed (`201`).
- [ ] Search members by name/email/phone and filter by `is_active`.
- [ ] Deactivating a member with no active borrows succeeds (`200`).
- [ ] Deactivating a member with an active borrow fails (`400 MEMBER_HAS_ACTIVE_BORROWS`).

### Borrow, Return & Fines (`FR-05`, `FR-06`)
- [ ] Unit tests for `calculate_overdue_and_fine`: early return (`₹0.00`), on-time return (`₹0.00`), 1 day late (`₹5.00`), 3 days late (`₹15.00`), exact `Decimal` return type.
- [ ] Issuing an available book to an active member returns `201`, sets `due_date = issue_date + 14 days`, sets `issued_by` from JWT, and decrements `available_copies` by `1`.
- [ ] Issuing when `available_copies == 0` returns `400 BOOK_UNAVAILABLE` and creates no record.
- [ ] Issuing to an inactive member returns `400 MEMBER_INACTIVE` and does not change stock.
- [ ] Issuing when member already has `MAX_BORROWS_PER_MEMBER` active borrows returns `400 MAX_BORROWS_EXCEEDED` (`DEC-020`).
- [ ] Issuing the same book twice to the same member while the first is still `BORROWED` returns `400 DUPLICATE_ACTIVE_BORROW` (`DEC-021`).
- [ ] Returning on time returns `200`, `fine_amount == "0.00"`, `status == "RETURNED"`, and increments `available_copies` by `1`.
- [ ] Returning an overdue record returns `200`, exact `fine_amount == overdue_days * ₹5.00`, and increments `available_copies` by `1`.
- [ ] Returning the same record twice returns `400 ALREADY_RETURNED` and does **not** increment `available_copies` again.
- [ ] `GET /borrow/records?status=OVERDUE` and `?overdue_only=true` return only active records with `due_date < today`.
- [ ] `GET /members/{member_id}/borrows` returns that member's full history with book metadata.
- [ ] *(Bonus interview-grade test)* Concurrent issue of last copy (2 threads hitting `POST /borrow/issue` simultaneously): exactly **1** returns `201`, **1** returns `400`, and `available_copies == 0` (never `-1`).

### Reports (`FR-07`)
- [ ] Dashboard works on an empty DB (all counts `0`, fines `"0.00"`, no `500` errors).
- [ ] Dashboard totals match seeded data and `borrowed_copies` equals active `BORROWED` record count.
- [ ] Overdue report lists overdue records oldest `due_date` first with correct `estimated_fine`.
- [ ] Most-borrowed report orders descending by borrow count, breaks ties by `book_id` (`DEC-024`), and respects `limit`.

---

## 5. End-to-End Manual Swagger UI Walkthrough

Before calling Version 1 complete, run this exact flow in `/docs`:

1. Hit `GET /api/v1/health` → confirm `connected`.
2. Hit `POST /api/v1/auth/login` as seeded `ADMIN` → copy JWT.
3. Create a `LIBRARIAN` via `POST /api/v1/users`.
4. Log in as the new `LIBRARIAN`; confirm `GET /api/v1/users` returns `403`.
5. Create category *Computer Science*.
6. Add book *Python Programming* with `total_copies: 2`.
7. Register two members: *Aarav* and *Diya*.
8. Issue *Python Programming* to *Aarav* → verify `available_copies` is `1`.
9. Issue *Python Programming* to *Diya* → verify `available_copies` is `0`.
10. Try issuing a third copy → verify `400 BOOK_UNAVAILABLE`.
11. Try deactivating *Aarav* → verify `400 MEMBER_HAS_ACTIVE_BORROWS`.
12. Return *Aarav*'s book → verify `available_copies` is `1`, `fine_amount` is `"0.00"`.
13. Try returning *Aarav*'s record again → verify `400 ALREADY_RETURNED` and stock stays `1`.
14. Check `GET /api/v1/reports/dashboard` and `GET /api/v1/reports/most-borrowed` → confirm accurate stats.


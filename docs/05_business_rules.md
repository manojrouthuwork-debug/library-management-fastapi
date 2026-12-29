# 05 — Business Rules Specification

**Document Version:** 1.0  
**Status:** Approved Baseline  
**Related Decisions:** `DEC-003`, `DEC-004`, `DEC-008`, `DEC-009`, `DEC-010`, `DEC-011`, `DEC-012`, `DEC-016` in [`07_decisions_log.md`](07_decisions_log.md)

Every rule has a unique ID so code comments, tests, and interview explanations can reference it directly.

---

## 1. Book Management Rules

| ID | Rule | Error / HTTP Status |
| :--- | :--- | :--- |
| **BR-BOOK-01** | Every book must belong to an existing category. | `404 CATEGORY_NOT_FOUND` |
| **BR-BOOK-02** | ISBN is normalized (spaces & hyphens stripped, uppercased for `'X'`) and must be unique across all books. | `409 ISBN_EXISTS` |
| **BR-BOOK-03** | `total_copies` must be an integer `>= 0`. When a book is created, `available_copies` is automatically set equal to `total_copies`. | `422 Validation Error` |
| **BR-BOOK-04** | When updating `total_copies`: let `borrowed_copies = current_total - current_available`. The new `total_copies` must satisfy `new_total >= borrowed_copies`, and `new_available = new_total - borrowed_copies` inside one transaction with row lock (`FOR UPDATE`). | `400 TOTAL_COPIES_BELOW_BORROWED` |
| **BR-BOOK-05** | A book with active (`BORROWED`) records cannot be deleted. Furthermore, because `borrow_records.book_id` uses `ON DELETE RESTRICT` to preserve historical reports/audit trails, deleting a book with *any* historical borrow records also returns `409 Conflict`. (If soft-archive is ever needed, log a new decision in `07_decisions_log.md`.) | `409 BOOK_HAS_ACTIVE_BORROWS` / `BOOK_HAS_BORROW_HISTORY` |
| **BR-BOOK-06** | Inventory invariant: `0 <= available_copies <= total_copies` always holds (enforced in both service layer and PostgreSQL `CHECK`). | DB Constraint |

**Example for `BR-BOOK-04`:**
- Book has `total_copies = 5`, `available_copies = 3` → `borrowed_copies = 2`.
- Updating `total_copies` to `7` succeeds → `available_copies` becomes `7 - 2 = 5`.
- Updating `total_copies` to `2` succeeds → `available_copies` becomes `2 - 2 = 0`.
- Updating `total_copies` to `1` **fails** (`400`) because 2 copies are currently with students!

---

## 2. Category Management Rules

| ID | Rule | Error / HTTP Status |
| :--- | :--- | :--- |
| **BR-CAT-01** | Category `name` must be trimmed, non-empty, and unique (case-insensitive check recommended in service layer plus DB `UNIQUE`). | `409 CATEGORY_NAME_EXISTS` |
| **BR-CAT-02** | A category with one or more associated books cannot be deleted. Reassign or remove its books first. | `409 CATEGORY_IN_USE` |

---

## 3. Member Management Rules

| ID | Rule | Error / HTTP Status |
| :--- | :--- | :--- |
| **BR-MEM-01** | Only active members (`is_active = true`) can borrow books. | `400 MEMBER_INACTIVE` |
| **BR-MEM-02** | A member cannot be deactivated (`is_active = false`) while they have one or more active (`BORROWED`) records. | `400 MEMBER_HAS_ACTIVE_BORROWS` |
| **BR-MEM-03** | Member `email` is optional, but when provided it must be lowercased, valid format, and unique across members. Multiple members may have `email = NULL`. | `409 MEMBER_EMAIL_EXISTS` |
| **BR-MEM-04** | Members are **not** hard-deleted in v1 — deactivate them instead so borrowing history remains intact. | Design Rule |

---

## 4. Book Issue Rules

| ID | Rule | Error / HTTP Status |
| :--- | :--- | :--- |
| **BR-ISS-01** | The book must exist and have `available_copies >= 1`. | `404` / `400 BOOK_UNAVAILABLE` |
| **BR-ISS-02** | The member must exist and have `is_active = true`. | `404` / `400 MEMBER_INACTIVE` |
| **BR-ISS-03** | Every issue creates a **new** row in `borrow_records` with `status = 'BORROWED'`, `return_date = NULL`, `fine_amount = 0.00`. | — |
| **BR-ISS-04** | `issued_by` is always derived from the authenticated user's JWT (`current_user.id`). | — |
| **BR-ISS-05** | `issue_date` is set by the server to the current library date; **default borrowing duration is 14 days**, so `due_date = issue_date + 14 days`. | — |
| **BR-ISS-06** | `books.available_copies` must decrease by `1` in the **exact same database transaction** as inserting `borrow_records`, after acquiring a row lock (`SELECT ... FROM books WHERE id = :book_id FOR UPDATE`). | Transaction / Race Guard |
| **BR-ISS-07** | A member may not have more than **`MAX_BORROWS_PER_MEMBER`** active (`BORROWED`) records (default **5**, `DEC-020`). | `400 MAX_BORROWS_EXCEEDED` |
| **BR-ISS-08** | A member may not have two active (`BORROWED`) records for the same `book_id` (`DEC-021`). | `400 DUPLICATE_ACTIVE_BORROW` |

### Concurrency Walkthrough (Why `FOR UPDATE` Matters)

Suppose *Python Programming* has **only 1 copy left** (`available_copies = 1`), and two librarians click **Issue** at the exact same millisecond:

- **Without row locking:** Both transactions read `available_copies = 1`, both think a copy is available, both insert a borrow record, and stock drops to `-1` (or corrupts!).
- **With `SELECT ... FOR UPDATE` inside a transaction:**
  1. Transaction A locks the `books` row, sees `available_copies = 1`, decrements to `0`, inserts Borrow Record #1, and **commits** (releases lock).
  2. Transaction B waits briefly for the lock, then reads the updated row (`available_copies = 0`), fails `BR-ISS-01`, rolls back cleanly, and returns `400 BOOK_UNAVAILABLE`.
  3. Even in the worst case, the PostgreSQL `CHECK (available_copies >= 0)` constraint acts as a final safety net!

---

## 5. Book Return Rules

| ID | Rule | Error / HTTP Status |
| :--- | :--- | :--- |
| **BR-RET-01** | Borrow record must exist. | `404 BORROW_RECORD_NOT_FOUND` |
| **BR-RET-02** | A book can only be returned **once**. Lock the `borrow_records` row (`FOR UPDATE`); if `status == 'RETURNED'`, reject immediately. | `400 ALREADY_RETURNED` |
| **BR-RET-03** | `return_date` is set by the server to the current library date. | — |
| **BR-RET-04** | `fine_amount` is calculated using `BR-FIN-01` through `BR-FIN-03` and saved on the record. | — |
| **BR-RET-05** | `status` becomes `'RETURNED'` and `books.available_copies` increases by `1` in the **exact same database transaction** (lock `borrow_records` row, then lock `books` row to keep a consistent lock ordering and prevent deadlocks). | Transaction / Race Guard |

---

## 6. Fine Calculation Rules

| ID | Rule |
| :--- | :--- |
| **BR-FIN-01** | **Fine rate:** **₹5.00 per overdue day** (`Decimal("5.00")`), configured via application settings (not duplicated as magic numbers across files). |
| **BR-FIN-02** | **Overdue days formula:** `overdue_days = max(0, (return_date - due_date).days)`. For an active unreturned record in reports/responses: `overdue_days = max(0, (today - due_date).days)`. |
| **BR-FIN-03** | **Fine formula:** `fine_amount = Decimal(overdue_days) * FINE_PER_DAY`. If returned on or before `due_date`, `overdue_days = 0` and `fine_amount = 0.00`. |
| **BR-FIN-04** | All monetary values use Python `Decimal` and PostgreSQL `NUMERIC(10, 2)` — never `float`. |

### Worked Examples

| Issue Date | Due Date (`+14 days`) | Return Date | Overdue Days | Fine Amount |
| :--- | :--- | :--- | :---: | :---: |
| 2026-11-26 | 2026-12-10 | 2026-12-08 (early) | `0` | **₹0.00** |
| 2026-11-26 | 2026-12-10 | 2026-12-10 (on time) | `0` | **₹0.00** |
| 2026-11-26 | 2026-12-10 | 2026-12-11 (1 day late) | `1` | **₹5.00** |
| 2026-11-26 | 2026-12-10 | 2026-12-13 (3 days late) | `3` | **₹15.00** |

---

## 7. Borrowing Record Lifecycle

```mermaid
stateDiagram-v2
    [*] --> BORROWED : Issue book (available_copies - 1)
    BORROWED --> OVERDUE : today > due_date (derived on read)
    BORROWED --> RETURNED : Return on/before due_date (fine = ₹0, available_copies + 1)
    OVERDUE --> RETURNED : Return after due_date (fine = days × ₹5, available_copies + 1)
    RETURNED --> [*]
```

| State | Stored in DB? | Description |
| :--- | :---: | :--- |
| `BORROWED` | Yes | Active loan where `return_date IS NULL` and `today <= due_date`. |
| `OVERDUE` | **No (Derived)** | Active loan where `status = 'BORROWED'`, `return_date IS NULL`, and `today > due_date`. Computed dynamically on read/query so no cron job is required. |
| `RETURNED` | Yes | Closed loan where `return_date IS NOT NULL`. Cannot be returned again. |

---

## 8. Authentication & Authorization Rules

| ID | Rule | Error / HTTP Status |
| :--- | :--- | :--- |
| **BR-AUTH-01** | Only `ADMIN` and `LIBRARIAN` users can log in. Library members do not have credentials in v1. | — |
| **BR-AUTH-02** | Inactive users (`is_active = false`) cannot log in and existing JWTs belonging to them are rejected on every request. | `401 Unauthorized` |
| **BR-AUTH-03** | Only `ADMIN` can access `/users` endpoints. | `403 Forbidden` |
| **BR-AUTH-04** | An `ADMIN` cannot deactivate their own account via `PATCH /users/{user_id}/status`. | `400 CANNOT_DEACTIVATE_SELF` |
| **BR-AUTH-05** | Login returns the same generic error message for unknown username and wrong password (prevents username enumeration). | `401 INVALID_CREDENTIALS` |

---

## 9. Reporting Rules

| ID | Rule |
| :--- | :--- |
| **BR-RPT-01** | `borrowed_copies` in dashboard reports is calculated as `SUM(total_copies - available_copies)` (which must match the count of `borrow_records` where `status = 'BORROWED'` — great consistency check for tests!). |
| **BR-RPT-02** | `overdue_records_count` counts `borrow_records` where `status = 'BORROWED' AND due_date < today`. |
| **BR-RPT-03** | `total_recorded_fines` sums `fine_amount` from `borrow_records` where `status = 'RETURNED'` (clearly distinct from `estimated_fine` on currently unreturned overdue books). |
| **BR-RPT-04** | Most-borrowed books ranks books by total `borrow_records` count (`COUNT(borrow_records.id)`), including returned and currently borrowed records, descending. Ties break by `book_id` ascending (`DEC-024`). |

---

## 10. Configurable Rules Noted for Future Decision

The following rules are **not** artificially hardcoded yet and are tracked in the **Open / Pending Decisions** section of [`07_decisions_log.md`](07_decisions_log.md):

- Maximum active borrows allowed per member at one time (e.g., unlimited vs max 3 or 5)
- Whether the same member can borrow two copies of the exact same book simultaneously
- Default library timezone for determining "today" (e.g., `Asia/Kolkata` vs `UTC`)
- Fine payment tracking (`paid` vs `unpaid`) — out of scope for v1, candidate for v2

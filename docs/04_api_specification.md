# 04 — API Specification

**Base URL:** `/api/v1`  
**Interactive Docs:** `/docs` (Swagger UI) and `/redoc` (ReDoc)  
**Document Version:** 1.0  
**Status:** Approved Baseline  
**Related Documents:** [`02_requirements.md`](02_requirements.md), [`03_database_design.md`](03_database_design.md), [`05_business_rules.md`](05_business_rules.md)

---

## 1. Global API Conventions

### Authentication

All endpoints **except** `GET /api/v1/health`, `POST /api/v1/auth/login`, and `POST /api/v1/auth/token` require:

```http
Authorization: Bearer <access_token>
```

### Pagination Envelope

All list endpoints accept `skip` (default `0`, `>= 0`) and `limit` (default `20`, `1..100`) and return:

```json
{
  "items": [],
  "total": 42,
  "skip": 0,
  "limit": 20
}
```

### Standardized Error Response Format

All error responses follow a predictable JSON shape:

```json
{
  "error_code": "BOOK_UNAVAILABLE",
  "message": "No available copies left for this book.",
  "details": {
    "book_id": 1,
    "available_copies": 0
  }
}
```

> `details` may be `null` or an object/list (for example, Pydantic field validation errors on `422`). Never expose Python tracebacks or secrets in `500` responses.

### Standard HTTP Status Codes

| Code | Meaning | When Used in LMS |
| :---: | :--- | :--- |
| `200` | OK | Successful read, update, status change, login, or return |
| `201` | Created | Resource created (user, category, book, member, borrow issue) |
| `204` | No Content | Successful deletion (book or category) |
| `400` | Bad Request | Business rule violation (book unavailable, member inactive, already returned, invalid stock reduction) |
| `401` | Unauthorized | Missing, invalid, or expired JWT token; wrong login credentials |
| `403` | Forbidden | Valid JWT, but role lacks permission (e.g., `LIBRARIAN` calling `/users`) |
| `404` | Not Found | Requested ID does not exist |
| `409` | Conflict | Unique constraint conflict (duplicate ISBN/email/username/category) or delete blocked by linked records |
| `422` | Unprocessable Entity | Request body/query validation failed (wrong type, negative number, missing required field) |
| `500` | Internal Server Error | Unexpected server error (logged internally, sanitized message returned) |

---

## 2. System Endpoint

### `GET /health`

- **Auth:** None
- **Purpose:** Verify API process and PostgreSQL connectivity.
- **Response `200`:**
```json
{
  "status": "ok",
  "database": "connected"
}
```
- **Response `503` (if DB unreachable):**
```json
{
  "status": "degraded",
  "database": "unreachable"
}
```

---

## 3. Authentication Endpoints

### `POST /auth/login`

- **Auth:** None
- **Purpose:** Authenticate an `ADMIN` or `LIBRARIAN` and issue a JWT access token.
- **Request:**
```json
{
  "username": "librarian",
  "password": "StrongPassword123"
}
```
- **Response `200`:**
```json
{
  "access_token": "<JWT_TOKEN>",
  "token_type": "bearer",
  "user": {
    "id": 2,
    "username": "librarian",
    "email": "librarian@college.edu",
    "role": "LIBRARIAN",
    "is_active": true
  }
}
```
- **Errors:** `401` (`INVALID_CREDENTIALS` or `USER_INACTIVE`).

### `POST /auth/token`

- **Auth:** None
- **Purpose:** OAuth2-compatible login for Swagger UI **Authorize** (`DEC-023`). Accepts `application/x-www-form-urlencoded` with `username` and `password` (same credentials as `POST /auth/login`).
- **Response `200`:**
```json
{
  "access_token": "<JWT_TOKEN>",
  "token_type": "bearer"
}
```
- **Errors:** Same as `POST /auth/login` (`401` `INVALID_CREDENTIALS` or `USER_INACTIVE`).

### `GET /auth/me`

- **Auth:** `ADMIN`, `LIBRARIAN`
- **Response `200`:** Current authenticated user object (never includes `password_hash`).
- **Errors:** `401`.

---

## 4. User Management Endpoints (`ADMIN` Only)

### `POST /users`

- **Auth:** `ADMIN`
- **Request:**
```json
{
  "username": "priya_lib",
  "email": "priya@college.edu",
  "password": "StrongPassword123",
  "role": "LIBRARIAN"
}
```
- **Response `201`:** Created user object (`id`, `username`, `email`, `role`, `is_active`, `created_at`).
- **Errors:** `401`, `403`, `409` (`USERNAME_EXISTS` / `EMAIL_EXISTS`), `422` (weak password/invalid email/invalid role).

### `GET /users`

- **Auth:** `ADMIN`
- **Query Params:** `role` (`ADMIN` | `LIBRARIAN`, optional), `is_active` (bool, optional), `skip`, `limit`.
- **Response `200`:** Paginated list of users (without `password_hash`).

### `PATCH /users/{user_id}/status`

- **Auth:** `ADMIN`
- **Request:**
```json
{
  "is_active": false
}
```
- **Response `200`:** Updated user object.
- **Errors:** `400` (`CANNOT_DEACTIVATE_SELF`), `401`, `403`, `404`.

---

## 5. Category Endpoints

### `POST /categories`

- **Auth:** `ADMIN`, `LIBRARIAN`
- **Request:**
```json
{
  "name": "Computer Science",
  "description": "Programming, algorithms, databases, and systems"
}
```
- **Response `201`:**
```json
{
  "id": 1,
  "name": "Computer Science",
  "description": "Programming, algorithms, databases, and systems",
  "created_at": "2026-12-29T15:00:00Z"
}
```
- **Errors:** `401`, `409` (`CATEGORY_NAME_EXISTS`), `422`.

### `GET /categories`

- **Auth:** `ADMIN`, `LIBRARIAN`
- **Query Params:** `search` (optional, name match), `skip`, `limit`.
- **Response `200`:** Paginated list of categories (each includes `book_count` as a helpful read-only field).

### `GET /categories/{category_id}`

- **Auth:** `ADMIN`, `LIBRARIAN`
- **Response `200`:** Category object (including `book_count`).
- **Errors:** `401`, `404`.

### `PUT /categories/{category_id}`

- **Auth:** `ADMIN`, `LIBRARIAN`
- **Request:** `{ "name": "CS & Engineering", "description": "Updated description" }`
- **Response `200`:** Updated category object.
- **Errors:** `401`, `404`, `409`, `422`.

### `DELETE /categories/{category_id}`

- **Auth:** `ADMIN`, `LIBRARIAN`
- **Response `204`:** No content.
- **Errors:** `401`, `404`, `409` (`CATEGORY_IN_USE` — one or more books belong to this category).

---

## 6. Book Endpoints

### `POST /books`

- **Auth:** `ADMIN`, `LIBRARIAN`
- **Request:**
```json
{
  "title": "Python Programming",
  "author": "Mark Lutz",
  "isbn": "978-1-4493-5573-9",
  "category_id": 1,
  "total_copies": 5
}
```
- **Behavior:** Server normalizes ISBN (`9781449355739`) and sets `available_copies = total_copies`.
- **Response `201`:**
```json
{
  "id": 1,
  "title": "Python Programming",
  "author": "Mark Lutz",
  "isbn": "9781449355739",
  "category_id": 1,
  "category_name": "Computer Science",
  "total_copies": 5,
  "available_copies": 5,
  "created_at": "2026-12-29T15:05:00Z"
}
```
- **Errors:** `401`, `404` (`CATEGORY_NOT_FOUND`), `409` (`ISBN_EXISTS`), `422` (`total_copies < 0`, blank title/author, invalid ISBN length).

### `GET /books`

- **Auth:** `ADMIN`, `LIBRARIAN`
- **Query Params:**
  - `search` (optional): case-insensitive substring match against `title`, `author`, or `isbn`
  - `category_id` (optional, int)
  - `available_only` (optional, bool — if `true`, filters `available_copies > 0`)
  - `skip` (default `0`), `limit` (default `20`, max `100`)
- **Response `200`:** Paginated list of book objects.

### `GET /books/{book_id}`

- **Auth:** `ADMIN`, `LIBRARIAN`
- **Response `200`:** Book object (with `category_name` and computed `borrowed_copies = total_copies - available_copies`).
- **Errors:** `401`, `404`.

### `PUT /books/{book_id}`

- **Auth:** `ADMIN`, `LIBRARIAN`
- **Request:**
```json
{
  "title": "Python Programming (6th Ed.)",
  "author": "Mark Lutz",
  "isbn": "9781449355739",
  "category_id": 1,
  "total_copies": 7
}
```
- **Behavior:** Checks `new_total_copies >= currently_borrowed_copies`. Adjusts `available_copies = new_total_copies - currently_borrowed_copies` inside a transaction with row lock.
- **Response `200`:** Updated book object.
- **Errors:** `400` (`TOTAL_COPIES_BELOW_BORROWED`), `401`, `404` (book or category), `409` (`ISBN_EXISTS`), `422`.

### `DELETE /books/{book_id}`

- **Auth:** `ADMIN`, `LIBRARIAN`
- **Response `204`:** No content.
- **Errors:** `401`, `404`, `409` (`BOOK_HAS_ACTIVE_BORROWS` or `BOOK_HAS_BORROW_HISTORY` — see `BR-BOOK-05`).

---

## 7. Member Endpoints

### `POST /members`

- **Auth:** `ADMIN`, `LIBRARIAN`
- **Request:**
```json
{
  "name": "Aarav Sharma",
  "email": "aarav@college.edu",
  "phone": "9876543210"
}
```
- **Response `201`:**
```json
{
  "id": 1,
  "name": "Aarav Sharma",
  "email": "aarav@college.edu",
  "phone": "9876543210",
  "is_active": true,
  "created_at": "2026-12-29T15:10:00Z"
}
```
- **Errors:** `401`, `409` (`MEMBER_EMAIL_EXISTS`), `422`.

### `GET /members`

- **Auth:** `ADMIN`, `LIBRARIAN`
- **Query Params:** `search` (name/email/phone), `is_active` (bool), `skip`, `limit`.
- **Response `200`:** Paginated list of members.

### `GET /members/{member_id}`

- **Auth:** `ADMIN`, `LIBRARIAN`
- **Response `200`:** Member object plus `active_borrow_count`.
- **Errors:** `401`, `404`.

### `GET /members/{member_id}/borrows`

- **Auth:** `ADMIN`, `LIBRARIAN`
- **Query Params:** `status` (`BORROWED` | `RETURNED`, optional), `overdue_only` (bool, optional), `skip`, `limit`.
- **Response `200`:** Paginated list of borrow records (same item shape as `GET /borrow/records`).
- **Errors:** `401`, `404`.

### `PUT /members/{member_id}`

- **Auth:** `ADMIN`, `LIBRARIAN`
- **Request:** `{ "name": "Aarav Sharma", "email": "aarav.s@college.edu", "phone": "9876543210" }`
- **Response `200`:** Updated member object.
- **Errors:** `401`, `404`, `409` (`MEMBER_EMAIL_EXISTS`), `422`.

### `PATCH /members/{member_id}/status`

- **Auth:** `ADMIN`, `LIBRARIAN`
- **Request:** `{ "is_active": false }`
- **Response `200`:** Updated member object.
- **Errors:** `400` (`MEMBER_HAS_ACTIVE_BORROWS`), `401`, `404`.

---

## 8. Borrowing Endpoints

### `POST /borrow/issue`

- **Auth:** `ADMIN`, `LIBRARIAN`
- **Request:**
```json
{
  "book_id": 1,
  "member_id": 1
}
```
  > `issued_by` is **never** sent in the request body — it is extracted from the authenticated user's JWT.
- **Response `201`:**
```json
{
  "id": 10,
  "book_id": 1,
  "book_title": "Python Programming",
  "member_id": 1,
  "member_name": "Aarav Sharma",
  "issued_by": 2,
  "issued_by_username": "librarian",
  "issue_date": "2026-12-29",
  "due_date": "2027-01-12",
  "return_date": null,
  "fine_amount": "0.00",
  "status": "BORROWED",
  "display_status": "BORROWED",
  "overdue_days": 0,
  "is_overdue": false
}
```
- **Errors:**
  - `400` `BOOK_UNAVAILABLE` (`available_copies == 0`)
  - `400` `MEMBER_INACTIVE` (`is_active == false`)
  - `400` `MAX_BORROWS_EXCEEDED` (active `BORROWED` count ≥ `MAX_BORROWS_PER_MEMBER`, default `5`, `DEC-020`)
  - `400` `DUPLICATE_ACTIVE_BORROW` (member already has active borrow for this `book_id`, `DEC-021`)
  - `401` Unauthorized
  - `404` `BOOK_NOT_FOUND` or `MEMBER_NOT_FOUND`
  - `422` Validation error

### `POST /borrow/return/{record_id}`

- **Auth:** `ADMIN`, `LIBRARIAN`
- **Request:** No body required.
- **Response `200`:**
```json
{
  "id": 10,
  "book_id": 1,
  "book_title": "Python Programming",
  "member_id": 1,
  "member_name": "Aarav Sharma",
  "issued_by": 2,
  "issued_by_username": "librarian",
  "issue_date": "2026-12-29",
  "due_date": "2027-01-12",
  "return_date": "2027-01-15",
  "fine_amount": "15.00",
  "status": "RETURNED",
  "display_status": "RETURNED",
  "overdue_days": 3,
  "is_overdue": false
}
```
- **Errors:**
  - `400` `ALREADY_RETURNED`
  - `401` Unauthorized
  - `404` `BORROW_RECORD_NOT_FOUND`

### `GET /borrow/records`

- **Auth:** `ADMIN`, `LIBRARIAN`
- **Query Params:**
  - `member_id` (optional, int)
  - `book_id` (optional, int)
  - `status` (optional: `BORROWED` | `RETURNED` | `OVERDUE` — note `OVERDUE` filters `status = 'BORROWED' AND due_date < today`)
  - `overdue_only` (optional, bool)
  - `skip`, `limit`
- **Response `200`:** Paginated list of borrow records.

### `GET /borrow/records/{record_id}`

- **Auth:** `ADMIN`, `LIBRARIAN`
- **Response `200`:** Single borrow record detail (same shape as issue/return response).
- **Errors:** `401`, `404`.

---

## 9. Reports Endpoints

### `GET /reports/dashboard`

- **Auth:** `ADMIN`, `LIBRARIAN`
- **Response `200`:**
```json
{
  "total_book_titles": 120,
  "total_copies": 480,
  "available_copies": 412,
  "borrowed_copies": 68,
  "total_members": 300,
  "active_members": 285,
  "overdue_records_count": 9,
  "total_recorded_fines": "135.00"
}
```

### `GET /reports/overdue`

- **Auth:** `ADMIN`, `LIBRARIAN`
- **Query Params:** `skip`, `limit`.
- **Response `200`:** Paginated list of overdue records ordered by oldest `due_date` first, each including `overdue_days` and `estimated_fine` (`overdue_days × ₹5.00`).

### `GET /reports/most-borrowed`

- **Auth:** `ADMIN`, `LIBRARIAN`
- **Query Params:** `limit` (default `10`, `1..50`). Results sort by `borrow_count` descending; ties use lowest `book_id` first (`DEC-024`).
- **Response `200`:**
```json
{
  "items": [
    {
      "book_id": 1,
      "title": "Python Programming",
      "author": "Mark Lutz",
      "isbn": "9781449355739",
      "borrow_count": 24,
      "available_copies": 3,
      "total_copies": 5
    }
  ]
}
```


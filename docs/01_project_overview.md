# 01 — Project Overview Specification

**Project:** Library Management System (LMS)  
**Document Version:** 1.0  
**Status:** Approved Baseline  
**Related Decisions:** `DEC-001` through `DEC-006` in [`07_decisions_log.md`](07_decisions_log.md)

> **Rule Reminder:** Every change to scope, users, or technology must be recorded in [`07_decisions_log.md`](07_decisions_log.md) and updated here.

---

## 1. Project Name

**Library Management System (LMS)**

## 2. Project Description

A REST API-based Library Management System built with **FastAPI** and **PostgreSQL** that allows librarians and administrators to manage books, categories, library members, book borrowing, book returns, overdue fines, and library activity reports.

The project is intentionally scoped so a learner with **basic Python knowledge (loops, functions, OOP)** can understand every line of code while still implementing real-world backend patterns suitable for a fresher/backend developer interview.

## 3. Real-World Example Scenario

Imagine a college library with **1,000 books** and **300 students**:

1. A librarian adds a new book (e.g., *Python Programming*, 5 copies) under a category (e.g., *Computer Science*).
2. A student registers as a library member (record created by the librarian).
3. The librarian issues a copy of the book to the student.
4. The system verifies the book is available and the member is active, decrements `available_copies` from `5` to `4`, records `issued_by`, and automatically sets `due_date = issue_date + 14 days`.
5. The student returns the book.
6. The system computes `overdue_days` and `fine_amount` (`₹5 × overdue_days` if late, otherwise `₹0`), marks the record `RETURNED`, and increments `available_copies` back to `5`.
7. The book is immediately available for the next student.

This end-to-end workflow is the heart of the application.

## 4. Project Objectives

- Digitize core library operations behind a clean, documented REST API.
- Maintain accurate multi-copy book inventory with database-level integrity.
- Manage library members and track their complete borrowing history.
- Track book issuing, due dates, and returns atomically inside database transactions.
- Automatically calculate overdue days and late return fines on return.
- Provide actionable library statistics and reporting queries.
- Teach core backend engineering skills: REST design, SQL modeling, transactions, authentication, authorization, migrations, and automated testing.

## 5. Target Users & Personas

| Role / Entity | Logs Into API? | Description |
| :--- | :--- | :--- |
| **Admin** | Yes (`role = "ADMIN"`) | Full system access. Manages application users (creating/deactivating librarians or admins) plus all library operations. |
| **Librarian** | Yes (`role = "LIBRARIAN"`) | Day-to-day operator. Manages categories, books, members, borrowing, returning, and viewing reports. Cannot manage application users. |
| **Member** | No (v1) | Students or patrons stored as database records in `members`. They do not have login accounts in Version 1. |

## 6. Technology Stack

We intentionally avoid extra infrastructure (no Redis, Celery, message queues, or frontend framework) in Version 1 so learners master the core backend stack first.

| Technology | Role | Why We Use It | Interview Talking Point |
| :--- | :--- | :--- | :--- |
| **Python** | Language | Clear syntax, ideal for learning backend fundamentals | Type hints, clean layered architecture |
| **FastAPI** | Web Framework | Fast, modern, auto-generates Swagger UI (`/docs`) | Dependency injection, async-ready, OpenAPI |
| **PostgreSQL** | Relational Database | Industry-standard SQL DB with strong constraints & locking | ACID transactions, `CHECK` constraints, `FOR UPDATE` |
| **SQLAlchemy (2.x)** | ORM | Maps Python classes to SQL tables & manages sessions | N+1 awareness, joins, aggregations, transactions |
| **Pydantic (v2)** | Data Validation | Validates API inputs and shapes JSON responses | Schema separation (ORM vs request vs response) |
| **JWT (`python-jose` or `PyJWT`) + `pwdlib`/bcrypt** | Authentication | Stateless bearer tokens & salted password hashing | AuthN vs AuthZ, RBAC, never storing plaintext passwords |
| **Alembic** | Database Migrations | Version-controls schema changes safely | Safe schema evolution instead of `create_all()` |
| **Pytest** | Testing | Automated unit & API integration tests | Test isolation, fixtures, regression safety |
| **Git & GitHub** | Version Control | Tracks code & spec history | Clean commits, PRs, spec-driven workflow |
| **Docker (Phase 8)** | Containerization | Reproducible local/deployment environment | Easy onboarding and consistent runtime |

> Note: Exact package choices (`PyJWT` vs `python-jose`, `bcrypt`/`pwdlib` vs `passlib`) and pinned versions will be finalized and logged in [`07_decisions_log.md`](07_decisions_log.md) during Phase 1 / Phase 6.

## 7. Project Scope

### Included in Version 1 (MVP)

- User authentication (login via JWT, `GET /auth/me`)
- Admin user management (create/list/activate/deactivate Admin & Librarian accounts)
- Category management (CRUD with safe delete protection)
- Book management (CRUD, search, category/availability filtering, multi-copy inventory)
- Member management (CRUD, search, activate/deactivate, borrowing history)
- Book issue management (availability & active-member checks, 14-day due date, transactional stock decrement)
- Book return management (duplicate-return guard, overdue & ₹5/day fine calculation, transactional stock increment)
- Reports & statistics (dashboard counts, overdue list, most-borrowed books)
- Health check endpoint (`GET /api/v1/health`)
- Automated Pytest suite, Swagger UI documentation, and Docker setup in Phase 8

### Explicitly Out of Scope for Version 1

- Online fine payments / payment gateway integration
- Fine waiver/collection accounting workflows (only calculated `fine_amount` is stored)
- Book reservations / hold queues
- Email, SMS, or push notifications
- Multiple library branches
- Member self-service portal / member login accounts
- Web/mobile frontend UI (Swagger UI is the interactive client in v1)
- Physical barcode/QR scanning

### Potential Future Enhancements (v2+)

- Member login & self-service borrowing history
- Fine payment tracking (`is_fine_paid`, `paid_at`)
- Book reservations queue when `available_copies == 0`
- Automated overdue reminder jobs
- React/Next.js or Flutter frontend consuming `/api/v1`

## 8. Expected Outcome & Success Criteria

Version 1 is considered **complete** when:

1. All 8 phases in [`06_project_roadmap.md`](06_project_roadmap.md) meet their Definition of Done (MVP reached when Phase 8 Pytest + Docker Compose pass).
2. PostgreSQL schema is created purely through Alembic migrations (no manual table edits).
3. All endpoints in [`04_api_specification.md`](04_api_specification.md) work in Swagger UI and match their documented schemas and status codes.
4. Inventory never goes negative or exceeds `total_copies`, even under invalid or concurrent requests.
5. Unauthorized and wrong-role requests are properly rejected with `401` and `403`.
6. Automated Pytest suite passes against an isolated test database.
7. Learners can explain every major concept (transactions, joins, aggregations, JWT, migrations) clearly in an interview setting.

## 9. Beginner Glossary

| Term | Plain-English Meaning |
| :--- | :--- |
| **REST API** | A way for clients (like Swagger or a frontend) to talk to a server using HTTP methods (`GET`, `POST`, `PUT`, `PATCH`, `DELETE`) and JSON. |
| **ORM** | Object-Relational Mapper (SQLAlchemy) — lets you work with database rows using Python classes instead of writing repetitive SQL strings. |
| **Schema (Pydantic)** | A contract defining what JSON data an API accepts (input) and returns (output). |
| **Migration (Alembic)** | A versioned script that safely changes database tables over time (like Git commits for your database). |
| **Transaction** | A group of database changes that either **all succeed together** or **all roll back together**. |
| **JWT** | JSON Web Token — a signed string proving who logged in and what role they have. |
| **RBAC** | Role-Based Access Control — deciding which endpoints `ADMIN` vs `LIBRARIAN` can call. |
| **Idempotency / Double-return guard** | Ensuring repeating a return request does not corrupt book stock a second time. |


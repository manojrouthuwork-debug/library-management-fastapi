# Library Management System (FastAPI + PostgreSQL)

A beginner-friendly, interview-ready REST API backend that teaches how a real-world system is designed, specified, built, tested, and deployed — phase by phase.

> **Core Project Rule ([`AGENTS.md`](AGENTS.md)):** Every decision must be recorded in spec files, so that context won't be lost.

## What Are We Building?

A backend API that helps a college or community library manage:

- Books, categories, and multi-copy inventory (`total_copies` vs `available_copies`)
- Library members and their borrowing history
- Book issuing with automatic due dates and availability checks
- Book returning with automatic overdue day and fine calculation
- Reports and library statistics
- Librarian & Admin authentication using JWT and role-based access control

No frontend is required initially — we interact with and test every endpoint through **Swagger UI** (`/docs`) and automated **Pytest** tests.

## Finalized Key Decisions (Quick Summary)

All decisions are formally tracked in [`docs/07_decisions_log.md`](docs/07_decisions_log.md).

| Area | Decision |
| :--- | :--- |
| Learner Level | Basic Python (loops, functions, OOP) |
| Tech Stack | Python, FastAPI, PostgreSQL, SQLAlchemy, Pydantic, JWT, Alembic, Pytest |
| Default Borrow Duration | **14 days** |
| Late Return Fine Rate | **₹5 per overdue day** |
| User Roles | **Admin** and **Librarian** |
| Login Access | **Only Admins and Librarians log in** (members are managed records) |
| API Base Path | `/api/v1` |
| Overdue Status | Derived dynamically from `due_date` for active `BORROWED` records |

## Specification & Implementation Docs

Start here before writing any code:

| Document | Purpose |
| :--- | :--- |
| [`AGENTS.md`](AGENTS.md) | Root rules, golden decision-recording rule, and teaching workflow |
| [`docs/01_project_overview.md`](docs/01_project_overview.md) | Purpose, example scenario, scope, tech stack, glossary |
| [`docs/02_requirements.md`](docs/02_requirements.md) | Functional (`FR-*`), non-functional (`NFR-*`), and role permissions |
| [`docs/03_database_design.md`](docs/03_database_design.md) | PostgreSQL schema, ER diagram, constraints, indexes, seed plan |
| [`docs/04_api_specification.md`](docs/04_api_specification.md) | REST API contract, request/response schemas, error format |
| [`docs/05_business_rules.md`](docs/05_business_rules.md) | Inventory, issue/return, fine rules, lifecycle & transactions |
| [`docs/06_project_roadmap.md`](docs/06_project_roadmap.md) | Target folder structure & 8-phase implementation guide |
| [`docs/07_decisions_log.md`](docs/07_decisions_log.md) | Decision log (ADRs), template, and open/pending decisions |
| [`docs/08_testing_strategy.md`](docs/08_testing_strategy.md) | Pytest setup, test matrix, edge cases, Swagger walkthrough |

## Teaching Approach

For every phase and feature, we follow a 6-step loop:

1. Understand what we are building.
2. Learn the concept required for the next feature.
3. Write the code ourselves.
4. Test the API in Swagger UI (and later Pytest).
5. Understand *why* the code works.
6. Record any new decisions in the spec files and move to the next module.

## Current Status

- **Current Phase:** Phase 7 Complete (Reports & Library Statistics).
- **Next Step:** Start **Phase 8: Automated Testing, Hardening, Docker & Deployment** in [`docs/06_project_roadmap.md`](docs/06_project_roadmap.md).

Local bootstrap (admin + demo data; credentials from `.env` / `.env.example`):

```bash
.venv/bin/python -m scripts.seed --demo
```

Then log in via Swagger **Authorize** (`POST /auth/token`) or `POST /auth/login` with JSON.


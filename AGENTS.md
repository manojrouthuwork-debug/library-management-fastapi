# AGENTS.md — Project Rules & Context Preservation

This file is the root governance document for the **Library Management System (FastAPI + PostgreSQL)** repository. Every contributor and AI assistant working in this workspace must follow these rules.

## Golden Rule

> **Every decision must be recorded in spec files, so that context won't be lost.**

Whenever a product, technical, architectural, schema, API, security, business-rule, or workflow decision is made, changed, or clarified:

1. **Log it immediately** in [`docs/07_decisions_log.md`](docs/07_decisions_log.md) with a unique ID (`DEC-XXX`), date, status, decision, rationale, alternatives considered, and affected spec files.
2. **Update every affected specification file** in `docs/` in the same change/turn so there is never a contradiction between docs.
3. **Never rely on chat history alone.** If a choice only exists in conversation, treat it as unrecorded and write it into the relevant spec file before implementing code.
4. **Keep specs and code in sync.** If implementation reveals a constraint or edge case that requires changing a design, update the spec and decision log first (or alongside the code change).

## Where Each Type of Decision Belongs

| Decision Type | Record In |
| :--- | :--- |
| Product scope, objectives, target users, tech stack | [`docs/01_project_overview.md`](docs/01_project_overview.md) |
| Functional / non-functional requirements, permissions | [`docs/02_requirements.md`](docs/02_requirements.md) |
| Tables, columns, constraints, indexes, migrations | [`docs/03_database_design.md`](docs/03_database_design.md) |
| Endpoints, payloads, query params, status codes, errors | [`docs/04_api_specification.md`](docs/04_api_specification.md) |
| Issue/return logic, inventory invariants, fine math, state rules | [`docs/05_business_rules.md`](docs/05_business_rules.md) |
| Phase order, folder structure, tasks, Definition of Done | [`docs/06_project_roadmap.md`](docs/06_project_roadmap.md) |
| Every decision (ADR history + open/pending questions) | [`docs/07_decisions_log.md`](docs/07_decisions_log.md) |
| Test strategy, fixtures, test matrix, Swagger checks | [`docs/08_testing_strategy.md`](docs/08_testing_strategy.md) |
| Local clone/run/Swagger/Pytest instructions for learners | [`docs/09_local_setup_guide.md`](docs/09_local_setup_guide.md) |

## Teaching & Engineering Principles

This project is designed for learners with **basic Python knowledge (loops, functions, OOP)** who want to understand how a real backend system works and prepare for fresher/backend developer interviews.

1. **Teach step by step — do not jump ahead.** Follow the 6-step loop for every feature:
   1. Understand what we are building and why it matters.
   2. Explain the single new concept needed for this step.
   3. Write clean, readable code together (one phase/module at a time).
   4. Test it in Swagger UI or Pytest.
   5. Explain why the code works (and what breaks if you skip a safeguard).
   6. Record any new decisions in the spec files before moving on.
2. **No premature complexity.** Do not add Redis, Celery, Kafka, microservices, or a frontend unless explicitly decided and logged in [`docs/07_decisions_log.md`](docs/07_decisions_log.md).
3. **Production-grade habits on a small scope.** Even though the app is beginner-friendly, enforce real backend fundamentals:
   - Explicit validation (Pydantic + PostgreSQL `CHECK` constraints)
   - Database transactions and row-level locking for inventory updates
   - Parameterized ORM queries (no raw string SQL interpolation)
   - Secure password hashing (no plaintext passwords)
   - Consistent HTTP status codes and error shapes
   - Automated tests for critical workflows and edge cases
4. **Update phase progress.** When completing a task or phase in [`docs/06_project_roadmap.md`](docs/06_project_roadmap.md), check off the items and note any deviations in [`docs/07_decisions_log.md`](docs/07_decisions_log.md).
5. **Confirm open decisions before coding them.** Check the **Open / Pending Decisions** section of [`docs/07_decisions_log.md`](docs/07_decisions_log.md) before implementing a feature that depends on an undecided rule.

## Spec Change Checklist

Before finishing any change that introduces or alters behavior:

- [ ] Added/updated a `DEC-XXX` entry in `docs/07_decisions_log.md`
- [ ] Updated affected file(s) in `docs/01_*.md` through `docs/09_*.md`
- [ ] Verified terminology, field names, statuses, and HTTP codes match across all specs
- [ ] Updated `README.md` if project scope, setup steps, or doc links changed


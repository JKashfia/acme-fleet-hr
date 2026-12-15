# Code Generation Plan - acme-api

This plan is the single source of truth for Code Generation. Steps run in order, and each is ticked as soon as it is done.

## Unit Context

| Item | Value |
|---|---|
| Unit | acme-api (the only unit; Units Generation skipped) |
| Workspace root | C:\Users\BS01449\Documents\acme-fleet-hr |
| Project type | Greenfield, single unit, Python 3.13 |
| Code location | app/ (approved code layout in application-design.md section 5), alembic/, tests/, docs/api/, tools/ at the workspace root; never aidlc-docs/ |
| Documentation | Markdown summaries in aidlc-docs/construction/acme-api/code/ |
| Stories | US-01 to US-08 (all) |
| Dependencies on other units | None |
| Interfaces | 31 operations in SRS section 5; error codes in SRS section 6 |
| Database entities owned | All 10 tables in the ERD (application-design.md section 3) |
| Tests | Named after the QA checkpoints (qa-checkpoints.md); executed in Build and Test |
| Working mode | The AI stops after each step so the user can commit; the AI never runs git commit or git push |

## Libraries (pinned in requirements.txt and requirements-dev.txt, which serve as the lock files)

| Purpose | Package |
|---|---|
| Web | fastapi, uvicorn |
| Data | sqlalchemy 2.0, alembic |
| Settings | pydantic-settings |
| Tokens | pyjwt |
| Time zone data on Windows | tzdata |
| Tests (dev) | pytest, pytest-cov, httpx |
| Linter (dev) | ruff |

Versions are the latest releases without known high or critical vulnerabilities, checked with `pip-audit` in Build and Test.

## Story Checklist

- [ ] US-01 Keep trucks and drivers with their document expiry dates
- [ ] US-02 Assign or cancel a trip, blocked when a document is not valid on the planned date
- [ ] US-03 See my profile, document status and trips in one call
- [ ] US-04 Start and complete a trip safely on retry
- [ ] US-05 Sign in and see only my own company's records
- [ ] US-06 Write bilingual templates and rules that are checked on save and cannot clash
- [ ] US-07 Dry-run a rule and run all rules, each letter once per cool-down
- [ ] US-08 Deliver letters in the driver's language and retry when mail fails

## Steps

### Step 1 - Project structure setup
- [x] pyproject.toml (project metadata, pytest and coverage settings, ruff settings), requirements.txt, requirements-dev.txt
- [x] .env.example listing every setting: DATABASE_URL, JWT_SECRET, JWT_EXPIRES_MINUTES, MAIL_OUTPUT_DIR, MAIL_FAIL_MODE, LOG_LEVEL, plus the seed password setting chosen in Question 1
- [x] .gitignore: keep the existing file and add the AI tool folders not yet listed (.cursor/, .kiro/, .amazonq/, .windsurf/, .continue/, .aider*, .codex/), plus mail_out/ and *.db
- [x] Makefile with install, migrate, seed, run, openapi, lint and test targets (test = pytest with coverage)
- [x] Empty packages: app/, app/core, app/auth, app/fleet, app/trips, app/idempotency, app/mobile, app/hr, tests/unit, tests/api

### Step 2 - Core business logic (app/core)
- [x] config.py, database.py, errors.py (AppError, handlers for 422 with details.fields and 500 without trace), i18n.py (en and bn message catalogue), clock.py, dates.py (Dhaka date, is_valid_on, working days, cool-down next date, Dhaka ISO), security.py (PBKDF2 hashing, JWT), pagination.py, logging.py (no personal data)

### Step 3 - Core unit tests (tests/unit)
- [x] QA-80 to QA-83, QA-90 and QA-91, plus a test that every error code has English and Bangla messages

### Step 4 - Repository layer: models and migrations
- [x] SQLAlchemy models for the 10 tables in their feature folders, with app/models.py importing all of them
- [x] alembic.ini, alembic/env.py (URL from settings), alembic/versions/0001_initial.py creating every table, unique constraint and index in the ERD

### Step 5 - Test fixtures (tests/conftest.py)
- [x] Fresh SQLite database per test created with the Alembic migration, a FixedClock at 2026-12-14 (Dhaka), a fake mail sender, factories for companies, users, trucks, drivers and trips, and token helpers per role

### Step 6 - Auth (US-05)
- [x] app/auth: models, schemas, repository, service, dependencies (get_current_user, require_role), router for POST /api/v1/auth/login
- [x] API tests: QA-21, QA-22, QA-58 (QA-25 and QA-57 moved to Step 7 and QA-60 to Step 10: they need a protected staff or HR route, which only exists from those steps)

### Step 7 - Fleet (US-01)
- [ ] app/fleet: schemas with OpenAPI examples, repository (company_id on every function), service, documents.check_documents, router for trucks and drivers (paging, sorting, q search)
- [ ] API tests: QA-01 to QA-05, QA-23, QA-24, QA-25, QA-41 to QA-45, QA-57, QA-59, QA-61

### Step 8 - Trips (US-02)
- [ ] app/trips: schemas, repository (including blocked-start events), service (assign, cancel, list, start, complete), router for /api/v1/trips
- [ ] API tests: QA-06 to QA-10, QA-46 to QA-48

### Step 9 - Idempotency and Mobile (US-03, US-04)
- [ ] app/idempotency: model, repository, service (request_hash, run_idempotent in one transaction)
- [ ] app/mobile: schemas, home service, router for /mobile/v1 (login, me, start, complete; Idempotent-Replayed header; messages in the driver's language)
- [ ] API tests: QA-11 to QA-20, QA-49 to QA-56, QA-97, QA-98

### Step 10 - HR templates (US-06)
- [ ] app/hr template_engine (validate, render, letter_values with Bangla digits), templates service, template routes
- [ ] Unit tests QA-84 to QA-86; API tests QA-26 to QA-28, QA-60, QA-66

### Step 11 - HR rules, dry run and run (US-06, US-07)
- [ ] app/hr rule schemas (validation per fact), evaluator (fact_value, matches, decide), rules service (CRUD with clash check, dry_run, run_all in one write transaction), rule routes
- [ ] Unit tests QA-87, QA-88; API tests QA-29 to QA-35, QA-63 to QA-65, QA-67 to QA-75

### Step 12 - HR letters, outbox and mail (US-08)
- [ ] app/hr mail (MailSender port, EmlFileMailSender), letters service (queue, process_outbox with retry schedule, list, retry), letter and outbox routes
- [ ] Unit test QA-89; API tests QA-36 to QA-40, QA-62, QA-76 to QA-79

### Step 13 - API layer wiring and documentation
- [ ] app/main.py: create_app() with routers, error handlers, request logging, OpenAPI title, tags and examples (success and error responses per route)
- [ ] app/export_openapi.py and docs/api/openapi.json generated from the app
- [ ] API tests: QA-92 to QA-94, QA-96

### Step 14 - Seed data (DoD-10)
- [ ] app/seed.py: three companies; per company a fleet manager, an HR officer and drivers (English and Bangla names, some documents expired or expiring); trucks; trips in each status; bilingual templates and rules; a few blocked starts and letters
- [ ] API test: QA-95

### Step 15 - Project documentation
- [ ] README.md (at least 150 words; headings Setup, Usage, Test; for install, migrate, seed, run and test give both the make command and the plain Windows PowerShell equivalent using a .venv; how to try each role with the seed users)
- [ ] SUBMISSION.md from the instructions' sample, filled with the answers to Question 2 (stack: python, project: project-3, track: code)

### Step 16 - Code summaries (aidlc-docs/construction/acme-api/code/)
- [ ] code-summary.md: files created per component, how each story and QA checkpoint maps to code and tests

## Questions

Please put a letter after each `[Answer]:` tag. If no option fits, choose the last option (Other) and describe what you want.

## Question 1
The course rules say never to commit a password, but seed users need one so the app can be tried at once. How should seed passwords work?

A) The seed command reads one demo password from SEED_PASSWORD in your .env (the committed .env.example lists the setting with an empty value); README tells you to set it before `make seed`; every seed user gets that password **(recommended: nothing secret is committed)**

B) The seed command generates a random password per user and prints the list once on the console when it runs

C) Other (please describe after [Answer]: tag below)

[Answer]: A - SEED_PASSWORD from .env, blank in .env.example

## Question 2
What should SUBMISSION.md say for your name and repo? (No angle-bracket placeholder may be left in it.)

A) Name "Kashfia" (from your git settings); write the GitHub repo as owner/name after the [Answer]: tag, e.g. `A, kashfia/acme-fleet-hr`

B) Other (please give the name and repo after [Answer]: tag below)

[Answer]: B - Name Kashfia, repo JKashfia/acme-fleet-hr, project-3, track code, stack python

## Question 3
The tests cover 98 QA checkpoints. Given the limited time, which tests should Code Generation write?

A) All 98 checkpoints **(recommended: the course rule says every acceptance criterion and edge case has a test)**

B) Story scenarios, business rules and gates only (QA-01 to QA-40 and QA-80 to QA-98, 59 tests); edge cases QA-41 to QA-79 marked as not yet automated in qa-checkpoints.md

C) Other (please describe after [Answer]: tag below)

[Answer]: A - All 98 checkpoints

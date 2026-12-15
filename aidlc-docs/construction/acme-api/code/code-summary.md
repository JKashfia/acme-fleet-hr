# Code Summary - acme-api

Unit: acme-api (one FastAPI application at the repository root). Generated in 16 steps by aidlc-docs/construction/plans/acme-api-code-generation-plan.md. Test results at the end of code generation: 102 tests pass, coverage 94%, ruff reports no errors.

## 1. Files by Component

| Component | Folder | Files | Notes |
|---|---|---|---|
| C-01 Core | app/core | config.py, database.py, clock.py, dates.py, i18n.py, errors.py, security.py, pagination.py, logging.py, schemas.py, openapi.py | Settings from .env; UTC timestamp column type; Dhaka dates and working days; English and Bangla messages for 16 error codes; error body and handlers; PBKDF2 passwords and JWT (secret of at least 32 characters, times checked against the app clock); paged and sorted lists; request log with ids only; Dhaka time output; examples on every operation |
| C-02 Auth | app/auth | models.py, schemas.py, repository.py, service.py, dependencies.py, router.py | Companies and users; staff and driver login; token and role checks (401, 403) |
| C-03 Fleet | app/fleet | models.py, schemas.py, repository.py, service.py, documents.py, router.py | Trucks and drivers; duplicates 409; search by plate or name (Bangla as stored); document checks |
| C-04 Trips | app/trips | models.py, schemas.py, repository.py, service.py, router.py | Assign, cancel, list, start, complete; blocked-start events |
| C-05 Idempotency | app/idempotency | models.py, repository.py, service.py | Request hash; stored answer per (user, key) in the same commit as the action |
| C-06 Mobile | app/mobile | schemas.py, service.py, router.py | /mobile/v1 login, me, start, complete; Idempotent-Replayed header |
| C-07 HR templates | app/hr | models.py, schemas.py, repository.py, template_engine.py, templates_service.py, router.py | Placeholder allow-list; single-pass rendering; Bangla digits |
| C-08 HR rules | app/hr | evaluator.py, rules_service.py (plus schemas, repository, router) | Rule checks per fact; one active rule per template; dry run; run in one transaction |
| C-09 HR letters | app/hr | letters_service.py, mail.py (plus schemas, repository, router) | Queue, outbox with 1, 5, 15, 60 minute retries, list, manual retry; .eml sender |
| C-10 Seed | app | seed.py | 3 companies, 80 trucks, 110 drivers, logins per role, sample trips, templates, rules, letters |
| C-11 Migrations | alembic | alembic.ini, env.py, script.py.mako, versions/0001_initial.py | 10 tables with unique constraints, check constraints and indexes |
| App | app | main.py, models.py, export_openapi.py | create_app; all models for Alembic; writes docs/api/openapi.json |

Project files: requirements.txt, requirements-dev.txt, pyproject.toml, Makefile, .env.example, .gitignore (additions), README.md, SUBMISSION.md, docs/api/openapi.json (31 operations). tools/md_to_xlsx.py makes the Excel copies of the business documents.

## 2. Stories to Code and Tests

| Story | Code | Tests (QA checkpoints) |
|---|---|---|
| US-01 Trucks and drivers | app/fleet | tests/api/test_fleet.py (QA-01 to QA-05, QA-41 to QA-45, QA-59, QA-61) |
| US-02 Assign or cancel a trip | app/trips, app/fleet/documents.py | tests/api/test_trips.py (QA-06 to QA-10, QA-46 to QA-48) |
| US-03 Driver home in one call | app/mobile/service.py | tests/api/test_mobile_home.py (QA-11 to QA-15, QA-49) |
| US-04 Start and complete safely | app/mobile/router.py, app/idempotency, app/trips/service.py | tests/api/test_mobile_trips.py (QA-16 to QA-20, QA-50 to QA-56, QA-98) |
| US-05 Sign in, own company only | app/auth, company_id in every repository | tests/api/test_auth.py (QA-21, QA-22, QA-58); tests/api/test_access.py (QA-23 to QA-25, QA-57, QA-97); QA-60 in tests/api/test_hr_templates.py |
| US-06 Templates and rules checked on save | app/hr template_engine, templates_service, rules_service | tests/api/test_hr_templates.py (QA-26 to QA-28, QA-60, QA-66); tests/api/test_hr_rules.py (QA-29, QA-30, QA-63 to QA-65, QA-67, QA-68) |
| US-07 Dry run and run, once per cool-down | app/hr evaluator, rules_service | tests/api/test_hr_rules.py (QA-31 to QA-35, QA-70 to QA-75) |
| US-08 Letters in the driver's language, retried | app/hr letters_service, mail | tests/api/test_hr_letters.py (QA-36 to QA-40, QA-62, QA-76 to QA-79) |

## 3. Business Rules and Gates to Tests

| Checkpoints | Test file |
|---|---|
| QA-80 to QA-83 (expiry, Dhaka date, working-day window, cool-down date) | tests/unit/test_dates.py |
| QA-84 to QA-86 (template checks, rendering as text, Bangla digits) | tests/unit/test_template_engine.py |
| QA-69, QA-87, QA-88 (calendar days, rule conditions, operators) | tests/unit/test_rules.py |
| QA-89 (retry schedule) | tests/unit/test_outbox.py |
| QA-90 (request hash) | tests/unit/test_idempotency_hash.py |
| QA-91 (salted password hash) | tests/unit/test_security.py |
| QA-92 to QA-94, QA-96 (no personal data in logs, no trace in a 500, committed OpenAPI matches, examples on every operation) | tests/api/test_platform.py |
| QA-95 (seed data usable) | tests/api/test_seed.py |

All 98 checkpoints in qa-checkpoints.md have a test of the same name. Four more tests are named after the requirement they check: test_every_error_code_has_english_and_bangla_message (SRS-MOB-04), test_driver_login_returns_driver_id_and_language (SRS-AUTH-02), test_mail_fail_mode_always_makes_every_send_fail (SRS-OUT-05) and test_retry_of_letter_that_has_not_failed_returns_422 (SRS-OUT-04).

Shared test setup is in tests/conftest.py: a database migrated once per run and copied for each test, a clock fixed at 2026-12-14 10:00 Dhaka, a fake mail sender, record factories and login helpers.

## 4. Choices Made During Code Generation

These are not set by the SRS; each is recorded in audit.md at the step where it was made.

| Choice | Reason |
|---|---|
| Rule reports list only drivers who match; others count in drivers_checked | Keeps the report readable with 110 drivers |
| The run returns one block per active rule, in the dry-run shape, plus all new letter ids | A run covers every active rule |
| The outbox sends only the calling HR officer's company's letters | Company boundary (D-09) |
| Retrying a letter that is not failed gives 422 VALIDATION_ERROR naming status | The SRS error list has no code for it |
| Trip start and complete do not commit; the idempotency service commits | The action and its stored answer are saved together (D-06) |
| JWT_SECRET must be at least 32 characters | HS256 needs a 256-bit key |
| make run adds --no-access-log | Uvicorn's access log prints search text; the app's own request log holds ids only |
| QA-25 and QA-57 tested in Step 7, QA-60 in Step 10 | They need a protected staff or HR route |

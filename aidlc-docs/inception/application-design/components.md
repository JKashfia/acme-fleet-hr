# Components

Unit: acme-api (one FastAPI app). Code is organised by feature (answer Q1 A), and each feature folder holds its own router, schemas, service, repository and models. Shared pieces live in app/core.

## Component List

| ID | Component | Folder | Purpose | Stories |
|---|---|---|---|---|
| C-01 | Core | app/core | Settings, database session, error types and handlers, en/bn message catalogue, clock, Dhaka dates and working days, password hashing and JWT, paging, privacy-safe logging | All |
| C-02 | Auth | app/auth | Companies and users, staff and driver login, current-user dependency, role checks | US-05 |
| C-03 | Fleet | app/fleet | Trucks and drivers: create, update, list, search; document validity check | US-01, US-02, US-03, US-04 |
| C-04 | Trips | app/trips | Assign, list, view, cancel (staff); start and complete (used by mobile); blocked-start events | US-02, US-04 |
| C-05 | Idempotency | app/idempotency | Store and replay mobile action responses by (user, key) | US-04 |
| C-06 | Mobile | app/mobile | Driver API under /mobile/v1: login, home in one call, start, complete | US-03, US-04 |
| C-07 | HR Templates | app/hr (templates) | Bilingual letter templates; placeholder validation and plain-text rendering | US-06 |
| C-08 | HR Rules | app/hr (rules) | Rule validation and clash check; fact evaluation; dry run; run with cool-down | US-06, US-07 |
| C-09 | HR Letters and Outbox | app/hr (letters) | Letter queue, outbox processing with retry, failed-letter list and retry, mail sender | US-08 |
| C-10 | Seed | app/seed.py | Load invented data after migrations | DoD-10 |
| C-11 | Migrations | alembic/ | Create and change the schema | DoD-10 |

## Responsibilities and Interfaces

### C-01 Core
- **Responsibilities**: read settings from the environment (.env.example lists them); give one SQLAlchemy session per request; define AppError(code, status, details) and turn every error into {code, message, details}, with 422 listing the fields and 500 carrying no trace; look up messages by code and language; give the current UTC time through a Clock that tests can fix; convert UTC to the Dhaka date; count working days (Sunday to Thursday); hash and verify passwords; issue and decode JWTs; apply page, page_size and sort; log requests without personal data.
- **Interfaces**: Python functions and FastAPI dependencies used by every feature; no HTTP routes.

### C-02 Auth
- **Responsibilities**: own the companies and users tables; check credentials; issue tokens carrying user id, role, company id and driver id; provide get_current_user and require_role dependencies.
- **Interfaces**: POST /api/v1/auth/login, POST /mobile/v1/auth/login (the mobile route lives in C-06 and calls C-02).

### C-03 Fleet
- **Responsibilities**: own the trucks and drivers tables; unique plate and licence number per company; search by plate or name, including Bangla; check the three documents for a driver and truck on a date and list each failure.
- **Interfaces**: /api/v1/trucks, /api/v1/drivers; check_documents for C-04 and C-06.

### C-04 Trips
- **Responsibilities**: own the trips and blocked_start_events tables; enforce the trip state machine; block assignment on the planned date and start on today's Dhaka date; record one blocked-start event per refused start; refuse start when the driver or truck is busy.
- **Interfaces**: /api/v1/trips; start_trip and complete_trip for C-06; count_blocked_starts for C-08.

### C-05 Idempotency
- **Responsibilities**: own the idempotency_records table; hash the request (method, path, body); replay a stored response; refuse the same key with a different request; store the response in the same transaction as the action (answer Q5 A).
- **Interfaces**: run_idempotent for C-06.

### C-06 Mobile
- **Responsibilities**: driver-only routes; assemble the home response in one call; call C-05 around start and complete; return error messages in the driver's language.
- **Interfaces**: /mobile/v1/auth/login, /mobile/v1/me, /mobile/v1/trips/{id}/start, /mobile/v1/trips/{id}/complete.

### C-07 HR Templates
- **Responsibilities**: own the letter_templates table; require all four texts; allow only listed placeholders; render as plain text, with dates in Bangla digits for Bangla letters.
- **Interfaces**: /api/v1/hr/templates; render for C-08 and C-09.

### C-08 HR Rules
- **Responsibilities**: own the letter_rules table; validate conditions per fact; enforce one active rule per template; compute licence_days_to_expiry (calendar days) and blocked_starts (working-day window); decide send or skip with the cool-down; build the dry-run report; run all active rules in one write transaction.
- **Interfaces**: /api/v1/hr/rules, /api/v1/hr/rules/dry-run, /api/v1/hr/rules/{id}/dry-run, /api/v1/hr/rules/run.

### C-09 HR Letters and Outbox
- **Responsibilities**: own the letters table; queue rendered letters; send due letters through the MailSender; schedule retries at 1, 5, 15 and 60 minutes and fail after 5 attempts; list letters; retry a failed letter. The default sender writes UTF-8 .eml files and can be set to fail.
- **Interfaces**: /api/v1/hr/letters, /api/v1/hr/letters/{id}/retry, /api/v1/hr/outbox/process; queue_letter for C-08.

### C-10 Seed and C-11 Migrations
- **Responsibilities**: `alembic upgrade head` creates the schema; `python -m app.seed` loads three companies, users for every role, trucks, drivers with English and Bangla names (some documents expired or expiring), trips in each status, templates and rules.
- **Interfaces**: command line only.

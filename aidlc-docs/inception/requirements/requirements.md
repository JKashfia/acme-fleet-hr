# Requirements - Acme Logistics Fleet and HR Letters

BMAD agent: Mary (Business Analyst)

| Field | Value |
|---|---|
| Project | Acme Logistics - Fleet and HR letters (project-3) |
| AI-DLC stage | INCEPTION - Requirements Analysis (Standard depth) |
| Source | docs-input/hr-question-paper-project-3.md; HR module common instructions (hr-module-common-instructions.md); answers in requirement-verification-questions.md and requirement-change-questions.md |
| Date | 2026-12-11 |
| Status | Amended 2026-12-14 for the HR module common instructions; draft for approval |

## 1. Intent Analysis

| Item | Assessment |
|---|---|
| User request | Build the backend for Acme Logistics: a REST API with a database and a versioned mobile API for drivers, from the project-3 brief |
| Request type | New Project (greenfield) |
| Scope estimate | System-wide, single service (one FastAPI app, one SQLite database) |
| Complexity estimate | Moderate: date rules in a fixed time zone, idempotency, multi-company isolation, data-driven letter rules, outbox retry |
| Requirements depth | Standard |
| Time budget | 4 hours total, so scope is kept to the six brief items plus what they need |

## 2. Business Context

Acme Logistics runs 80 trucks and 110 drivers from one depot for three client companies. Four problems drive the project:

1. A truck left with an expired licence and insurance, was stopped by police, and a client threatened to leave.
2. Warning letters are handwritten, late, sometimes doubled, and English only, though half the drivers read Bangla.
3. The drivers' phone app logs two trips when the signal drops.
4. Client companies' data must never mix.

The operations director asks for: no unsafe trip; reliable trips on a bad network; letter rules HR can change without a release; no data crossing between client companies.

## 3. Actors

| Actor | Description | Uses |
|---|---|---|
| Fleet manager | Manages trucks, drivers and trips for one client company | Back-office REST API |
| HR officer | Writes letter templates and rules, runs dry runs and real runs, watches the outbox, for one client company | Back-office REST API |
| Driver | Starts and completes assigned trips on a phone with a poor signal; reads English or Bangla | Mobile API /mobile/v1 |
| Scheduler (system) | An external scheduler (cron or Windows Task Scheduler) that calls the run and outbox endpoints | Back-office REST API with an HR token |

## 4. Decisions Taken From the Clarifying Questions

| Q | Topic | Decision |
|---|---|---|
| Q1 | Detailed spec | Not accessible; proceed with the brief only; interpretations recorded as assumptions in the SRS |
| Q2 | Authentication | Username and password login returning a JWT bearer token that carries user id, role and client company |
| Q3 | Company visibility | Every user belongs to exactly one client company; no cross-company user; companies and users are seeded |
| Q4 | "Expires today" | A document with expiry date D is invalid from 00:00 Asia/Dhaka on D |
| Q5 | Trip lifecycle | assigned -> started -> completed; fleet manager may cancel an assigned trip |
| Q6 | Retry safety | Idempotency-Key header per driver action; replay returns the stored response; same key with a different body returns 409 |
| Q7 | Mobile screens | Home (GET /mobile/v1/me), Start trip, Complete trip |
| Q8 | Error body | {code, message, details}; mobile messages in the driver's language; back-office in English |
| Q9 | Rule facts | Two facts: days until licence expiry; blocked trip-start attempts in the last N days |
| Q10 | Rule format | Structured JSON validated by schema; no expression language |
| Q11 | Rule clashes | One active rule per template per company; a second is rejected with 409 |
| Q12 | Cool-down | Per rule, default 30, 1 to 365 (working days since CQ1); same letter = same company + driver + template |
| Q13 | Evaluation | On demand: run endpoint and dry-run endpoint; external scheduler may call run daily |
| Q14 | Mail | Outbox table; pluggable sender, default fake sender writing .eml files; backoff 1, 5, 15, 60 min; 5 attempts then failed |
| Q15 | Templates | Plain text with {{placeholder}} from an allow-list; string replacement only; unknown placeholders rejected on save |
| Q16 | Languages | English and Bangla subject and body both required on every template |
| Q17 | Dry run | Readable JSON report per driver with matched value, send/skip reason and rendered preview; nothing saved or sent |
| Q18 | Security extension | Not enabled |
| Q19 | Resiliency extension | Not enabled |
| Q20 | Property-based testing extension | Not enabled |

## 4a. Decisions Taken From the Requirement-Change Questions (2026-12-14)

| Q | Topic | Decision |
|---|---|---|
| CQ1 | Working days (Friday and Saturday are the weekend) | Rule cool-down and the blocked-start window count working days (Sunday to Thursday). Days until licence expiry stays in calendar days, because it counts down to a legal calendar date |
| CQ2 | Excel copies | One Excel copy per business document at the top of aidlc-docs/ (e.g. aidlc-docs/brd.xlsx) |
| CQ3 | Starter files | No starter exists: AI-DLC standard paths are kept; SUBMISSION.md and a Makefile (install and test targets) are created from the instructions' sample |
| CQ4 | Migrations | Alembic |
| CQ5 | A manager's team | A fleet manager's or HR officer's team is their whole client company; a driver sees only their own records |

## 5. Functional Requirements

| ID | Area | Requirement | Brief item |
|---|---|---|---|
| FR-01 | Auth | Staff log in at POST /api/v1/auth/login and drivers at POST /mobile/v1/auth/login with username and password; both receive a JWT with user id, role and company id | 03 |
| FR-02 | Isolation | Every business record (truck, driver, trip, template, rule, letter, idempotency record, blocked-start event) carries exactly one company id, taken from the caller's token, never from the request body | 03 |
| FR-03 | Isolation | Every read and write is filtered by the caller's company; a record of another company is answered as 404 Not Found, so its existence is not revealed; a driver sees only their own profile, trips and letters, and anyone else's answers 404 | 03 |
| FR-04 | Fleet | Fleet manager can create, list, view and update trucks (plate number, registration expiry date, insurance expiry date) | 01 |
| FR-05 | Fleet | Fleet manager can create, list, view and update drivers (name, phone, email, preferred language en or bn, licence number, licence expiry date); HR officer can list and view drivers | 01, 04 |
| FR-06 | Safety | A document is valid on a Dhaka calendar date T only if T is strictly before its expiry date | 01 |
| FR-07 | Safety | Assigning a trip is rejected if the driver's licence, or the truck's registration or insurance, is not valid on the trip's planned date; the error lists every failing document | 01 |
| FR-08 | Safety | Starting a trip is rejected if any of the three documents is not valid on the current Dhaka date; the error lists every failing document | 01 |
| FR-09 | Safety | Each rejected trip start is recorded as one blocked-start event for the driver (a retried request with the same idempotency key does not add another) | 01, 04 |
| FR-10 | Trips | Fleet manager can assign a trip: truck, driver, origin, destination, planned date (today or later, Dhaka) | 01 |
| FR-11 | Trips | Fleet manager can list and view trips and cancel a trip in status assigned | 01 |
| FR-12 | Trips | Driver can start their own assigned trip and complete their own started trip through the mobile API; a driver or truck cannot have two started trips at once | 02 |
| FR-13 | Mobile | GET /mobile/v1/me returns in one response the driver profile, the status of the driver's licence and of the documents of trucks on their trips, and their assigned and started trips | 02 |
| FR-14 | Mobile | Start and complete require an Idempotency-Key header; a retry with the same key returns the original status and body and never creates a second effect | 02 |
| FR-15 | Mobile | Reusing an Idempotency-Key with a different request returns 409 IDEMPOTENCY_KEY_REUSED | 02 |
| FR-16 | Errors | Every error returns {code, message, details}; 422 errors list each bad field by name in details; mobile API messages are in the driver's preferred language (en or bn); back-office messages are in English; an unexpected error returns 500 INTERNAL_ERROR with no stack trace | UX |
| FR-17 | Templates | HR officer can create, list, view and update letter templates with a key, English subject and body, and Bangla subject and body; all four texts are required | 04, 06 |
| FR-18 | Templates | Template text may contain only {{placeholder}} names from a fixed allow-list; any other placeholder or malformed braces are rejected on save | 06 |
| FR-19 | Templates | Rendering replaces placeholders with values as plain text; template text is never executed or evaluated | 06 |
| FR-20 | Rules | HR officer can create, list, view, update and deactivate rules stored as data: name, condition {fact, op, value, window_days}, template, cool-down days, active flag; no release needed | 04 |
| FR-21 | Rules | Facts: licence_days_to_expiry (no window) and blocked_starts (window_days 1 to 365, counted in working days); operators <, <=, >, >=, ==; integer value; invalid rules rejected with a clear error per field | 04 |
| FR-22 | Rules | Only one active rule per template per company; saving or activating a second returns 409 RULE_CONFLICT naming the existing rule | 04 |
| FR-23 | Run | POST /api/v1/hr/rules/run evaluates all active rules for the caller's company and queues one letter per matching driver, unless the same letter (company + driver + template) was queued within the rule's cool-down, counted in working days | 04 |
| FR-24 | Dry run | HR officer can dry-run a saved rule or an unsaved rule body; the report shows each matching driver, language, matched fact value, send or skip with reason, and the rendered letter; nothing is stored or sent | 05 |
| FR-25 | Letters | Letters are rendered in the driver's preferred language at queue time and stored in an outbox with status pending, sent or failed | 04 |
| FR-26 | Mail | POST /api/v1/hr/outbox/process sends due letters through the mail sender; on failure retries after 1, 5, 15 and 60 minutes; after 5 failed attempts the letter is failed | 04 |
| FR-27 | Mail | HR officer can list letters with status and last error, and manually retry a failed letter | 04 |
| FR-28 | Mail | The default mail sender writes each letter as a UTF-8 .eml file to a local folder and can be configured to fail, for testing | 04 |
| FR-29 | Docs | Swagger UI (/docs) shows every endpoint with request and response examples, including error examples | UX |
| FR-30 | Data | The database schema is created by Alembic migrations; a seed command then loads invented data: three client companies, users for every role, trucks and drivers (English and Bangla names) including some with expired or expiring documents, trips in each status, English/Bangla templates and rules | All |
| FR-31 | Lists | Every list endpoint (trucks, drivers, trips, templates, rules, letters) is paged (page, page_size default 20, max 100), can be sorted, and filtered: trips by status, driver and planned date range; letters by status and driver | Instructions |
| FR-32 | Search | Drivers can be searched by name and trucks by plate number; search works with Bangla and English text | Instructions |
| FR-33 | Docs | The OpenAPI document is committed as docs/api/openapi.json and matches every endpoint in the code | Instructions |

## 6. Non-Functional Requirements

| ID | Category | Requirement |
|---|---|---|
| NFR-01 | Technology | Python 3.13, FastAPI, SQLite; no Docker, no frontend |
| NFR-02 | Time | All date rules use Asia/Dhaka (UTC+6, no daylight saving); timestamps stored in UTC; the clock is injectable for tests |
| NFR-03 | Reliability | Retried mobile requests are safe (idempotency); letter sending survives mail failures (outbox with retry) |
| NFR-04 | Isolation | No API path returns or changes data of another company; covered by automated tests for each resource |
| NFR-05 | Security | Passwords stored as salted hashes; JWT signed with a secret from configuration and with an expiry; no stack traces in error responses; templates never evaluated as code |
| NFR-06 | Localisation | Bangla text stored and returned as UTF-8 without corruption in the API, the database and .eml files |
| NFR-07 | Usability | Mobile: one call per screen; error messages ready to show as they are |
| NFR-08 | Performance | Data volume is small (80 trucks, 110 drivers); typical requests respond within 300 ms on a developer laptop |
| NFR-09 | Testability | Every acceptance criterion and edge case has at least one test named after it; unit tests (tests/unit) cover each business rule away from the database and network; API tests (tests/api) call each endpoint with good and bad input and check status and body; one command (make test) runs all tests and writes a coverage report; ruff reports no errors |
| NFR-10 | Maintainability | API versioned: back office under /api/v1, mobile under /mobile/v1; short functions, no duplicated code, no dead code or debug lines |
| NFR-11 | Privacy | Logs hold ids, codes and timings only: never passwords, tokens, names, emails, phone numbers or letter text |
| NFR-12 | Configuration | Every setting is listed in a committed .env.example; .env, passwords, keys and tokens are never committed |
| NFR-13 | Operability | The app is installed, migrated, seeded and started with the commands in README.md (Setup, Usage, Test), wrapped by a Makefile; no Docker |
| NFR-14 | Localisation | Names, letters and searches work in Bangla and English from saving to printing |
| NFR-15 | Security | Every route checks the caller's role on the server; a wrong role gets 403 |

## 7. Out of Scope

- Mobile app, GPS tracking, fuel, maintenance, bulk downloads (brief).
- Frontend or admin UI; Docker.
- User and company management API (seeded instead), password reset, token refresh.
- Real SMTP delivery (pluggable sender only; the fake sender is the default).
- In-app scheduler (an external scheduler calls the endpoints).
- Late-trip or incident facts in rules.

## 7a. Deliverables Required by the HR Module Instructions

| Deliverable | Location |
|---|---|
| Business documents (.md) | aidlc-docs/inception/... |
| Excel copy of each business document | aidlc-docs/ (top level), same name as the .md |
| Architecture diagram and ERD (Mermaid) | aidlc-docs/inception/application-design/ |
| OpenAPI document | docs/api/openapi.json |
| Settings template | .env.example |
| Run and test commands | README.md (Setup, Usage, Test; at least 150 words) and Makefile (install, test) |
| Submission form | SUBMISSION.md |

## 8. Assumptions

| ID | Assumption |
|---|---|
| A-01 | The detailed spec linked from the brief is not available; the brief is the full source |
| A-02 | Each truck and each driver belongs to exactly one client company |
| A-03 | Every driver has an email address used to "mail" letters |
| A-04 | Letters are addressed to drivers only |
| A-05 | One depot means no depot or location model is needed |

## 9. Summary of Key Requirements

- No unsafe trip: three document checks at assignment (planned date) and at start (today), in Dhaka time, expiry day counts as expired.
- Reliable trips: Idempotency-Key on every mobile action; replay returns the first answer.
- Isolation: company id from the token on every record and every query; other companies' records are 404.
- HR rules as data: two facts, JSON conditions, one active rule per template, per-rule cool-down in working days, bilingual safe templates, dry run, outbox with retry.
- Course rules: paged and searchable lists (Bangla too), Alembic migrations and seed data, committed OpenAPI file, no personal data in logs, tests named after acceptance criteria with coverage and a clean linter.

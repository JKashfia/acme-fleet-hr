# Software Requirements Specification (SRS) - Acme Fleet and HR Letters API

BMAD agent: Winston (Architect)

| Field | Value |
|---|---|
| System | Acme Fleet and HR Letters API |
| Version | 0.2 (amended 2026-12-14 for the HR module common instructions; draft for approval) |
| Date | 2026-12-11 |
| Inputs | requirements.md, brd.md, prd.md, requirement-verification-questions.md, requirement-change-questions.md, HR module common instructions |

## 1. Introduction

### 1.1 Purpose
This SRS specifies the behaviour, interfaces, data and decisions for the backend described in the project-3 brief. The brief's "You decide" items are answered with reasons in section 3.

### 1.2 Scope
One FastAPI service with one SQLite database, exposing a back-office REST API under /api/v1 and a driver API under /mobile/v1. No mobile app, no frontend, no Docker.

### 1.3 Definitions

| Term | Meaning |
|---|---|
| Dhaka date | The calendar date in time zone Asia/Dhaka (UTC+6, no daylight saving) |
| Document | Driver licence, truck registration or truck insurance, each with an expiry date |
| Company | One of the client companies; the tenant boundary |
| Blocked start | A trip start request rejected because a document is not valid |
| Same letter | Same company + same driver + same template |
| Cool-down | Number of working days during which the same letter is not queued again |
| Working day | Sunday to Thursday (Dhaka date); Friday and Saturday are the weekend |
| Outbox | Table of letters waiting to be sent, sent, or failed |

## 2. Overall Description

### 2.1 Architecture

Layered monolith:

```
+----------------------------------------------------+
| HTTP routers: /api/v1 (staff), /mobile/v1 (driver) |
+----------------------------------------------------+
| Auth and company context (JWT -> user, role,       |
| company id); error handler (code/message/details)  |
+----------------------------------------------------+
| Services: fleet, trips, idempotency, templates,    |
| rules (validate, evaluate, dry run, run), outbox   |
+----------------------------------------------------+
| Repositories (SQLAlchemy); every query filtered    |
| by company id                                      |
+----------------------------------------------------+
| SQLite database | Clock port | MailSender port     |
+----------------------------------------------------+
```

Text alternative: requests enter through two routers, pass authentication and company context, call services, which use company-filtered repositories over SQLite. Time comes from an injectable Clock, mail goes through an injectable MailSender.

### 2.2 Technology

| Concern | Choice | Reason |
|---|---|---|
| Language | Python 3.13 | Given |
| Web framework | FastAPI with Pydantic v2 | Given; OpenAPI examples built in |
| Database | SQLite via SQLAlchemy 2.0 | One depot, 80 trucks and 110 drivers fit easily in one file; nothing to install or run, so the app starts with one command; supports transactions for idempotency and rule runs; UTF-8 text for Bangla. SQLAlchemy keeps company filtering in one place and allows a later move to PostgreSQL |
| Migrations | Alembic | Standard for SQLAlchemy; the schema is versioned and created with one command |
| Tokens | PyJWT, HS256, 12-hour expiry | Small, standard |
| Passwords | hashlib.pbkdf2_hmac (SHA-256, random salt) | Standard library, no native build on Windows |
| Time zone | zoneinfo with the tzdata package | Windows has no IANA database built in |
| Tests | pytest, pytest-cov, FastAPI TestClient | Standard; coverage report per run |
| Linter | ruff | Fast; one tool for lint and import order |

### 2.3 Roles and Permissions

| Capability | fleet_manager | hr_officer | driver |
|---|---|---|---|
| Trucks: create, update, list, view | Yes | No | No |
| Drivers: create, update | Yes | No | No |
| Drivers: list, view | Yes | Yes | No |
| Trips: assign, cancel, list, view | Yes | No | No |
| Mobile: me, start, complete (own trips only) | No | No | Yes |
| Templates, rules, dry run, run, letters, outbox | No | Yes | No |

A wrong role gets 403 FORBIDDEN. A driver acting on a trip that is not theirs gets 404 NOT_FOUND.

## 3. Design Decisions (brief "You decide" items)

| ID | Question | Decision | Reason |
|---|---|---|---|
| D-01 | What does "expires today" mean? | A document with expiry date D is valid only on Dhaka dates strictly before D. On D it is expired from 00:00 Dhaka. | The director's first ask is "no unsafe trip". A trip started on D can run past midnight on an expired document, and the police stop showed the cost of being wrong. Being one day strict costs little: fleet managers see expiry dates ahead of time. |
| D-02 | How is a rule written and validated? | A rule is JSON: condition {fact, op, value, window_days}, template_id, cooldown_days, active. Pydantic validates it on save: fact in {licence_days_to_expiry, blocked_starts}; op in {<, <=, >, >=, ==}; value an integer (-3650 to 3650); window_days required (1 to 365) for blocked_starts and forbidden for licence_days_to_expiry; cooldown_days 1 to 365 (default 30). Errors name the field. There is no expression language. | Data, not code: HR can change rules without a release, nothing is evaluated, and every rule can be checked fully on save. Two facts cover the brief's warning-letter cases within the time budget. |
| D-03 | How are rules kept from clashing? | At most one active rule per (company, template). Creating, updating or activating a second returns 409 RULE_CONFLICT naming the existing rule. Rules for different templates may both match a driver; each sends its own letter. | A template is "a letter". If two rules could send the same letter, which one owns the cool-down and wording would be unclear. One owner per letter makes the result predictable and the dry run easy to read. |
| D-04 | How long is the cool-down and what is the same letter? | Cool-down is set per rule in working days, default 30, allowed 1 to 365. The same letter is same company + driver + template. A letter is not queued if any letter (pending, sent or failed) with that key was created on or after the start of the cool-down window: the Dhaka date that lies cool-down working days before today (see D-08). Editing or re-creating the rule does not reset it. | Keying the cool-down on the template rather than the rule stops doubled letters even when a rule is edited or re-created, a default of 30 working days (about six weeks) gives a driver time to act before the same letter comes again, and counting failed letters keeps a broken address from being mailed every day while HR sees the failure and can retry it by hand. |
| D-05 | Where are documents checked? | At assignment against the trip's planned date (which must be today or later); at start against today's Dhaka date. | Assignment checks the date the trip will run, so a trip next week is not assigned on insurance that ends in three days. The start check catches anything that expired since. |
| D-06 | How are retries made safe? | Idempotency-Key header (1 to 100 characters) required on mobile start and complete. Stored per (driver user, key) with a hash of method, path and body, and the response status and body, in the same transaction as the effect. A replay returns the stored response; a different request with the same key gets 409. Blocked-start responses are stored too, so a retry does not count a second blocked start. | Phones retry on a weak signal. Storing the response with the effect in one transaction makes "do it once, answer the same" hold even after a crash between the two. |
| D-07 | How are templates kept safe? | Placeholders are {{name}} with name from an allow-list; rendering is plain string replacement of known names; values are inserted as text and never re-scanned. Unknown names, unbalanced braces and empty texts are rejected on save. | The brief: templates are text and never run as code. No template engine means no code-execution path. |
| D-08 | How are working days counted? | Working days are Sunday to Thursday. A window of N working days starts at 00:00 Dhaka on the Nth working day counting back from today (today counts if it is a working day) and ends now. Events on a Friday or Saturday inside that span count. Applies to the cool-down and the blocked-start window. Days until licence expiry stays in calendar days. Public holidays are not modelled. | The HR module rules say to count working days only, with Friday and Saturday as the weekend. Expiry is a legal calendar date, so counting it in working days would misstate when a document lapses. Holidays would need a maintained calendar, which is out of scope. |
| D-09 | Who is a manager's team? | A fleet manager's or HR officer's team is their whole client company. A driver sees only their own records; anyone else's answer 404. | Acme assigns drivers to client companies, not to individual managers, and each company has its own staff. |

## 4. Functional Requirements (detailed)

### 4.1 Authentication and Isolation

| ID | Requirement |
|---|---|
| SRS-AUTH-01 | POST /api/v1/auth/login accepts {username, password} for fleet_manager and hr_officer users and returns {access_token, token_type, expires_in, role, company_id}. |
| SRS-AUTH-02 | POST /mobile/v1/auth/login does the same for driver users and also returns driver_id and language. |
| SRS-AUTH-03 | Wrong credentials return 401 AUTH_INVALID_CREDENTIALS without saying which part was wrong. Missing, malformed or expired tokens return 401 AUTH_REQUIRED. |
| SRS-ISO-01 | The company id is read only from the token. Request bodies have no company field. |
| SRS-ISO-02 | Every repository query includes company_id = token company. Ids of another company give 404 NOT_FOUND. |
| SRS-ISO-03 | References in a request (truck_id, driver_id, template_id) must belong to the caller's company, or the request gets 404 NOT_FOUND naming the field. |

### 4.2 Fleet and Trips

| ID | Requirement |
|---|---|
| SRS-FLT-01 | Truck: plate_number (unique per company), registration_expiry (date), insurance_expiry (date). |
| SRS-FLT-02 | Driver: full_name, phone, email, language (en or bn), licence_number (unique per company), licence_expiry (date). |
| SRS-TRP-01 | POST /api/v1/trips {truck_id, driver_id, origin, destination, planned_date}. planned_date earlier than today (Dhaka) gives 422 PLANNED_DATE_IN_PAST. |
| SRS-TRP-02 | If any document is not valid on planned_date, the trip is not created and the response is 422 TRIP_BLOCKED with details.failures = list of {document, expiry_date, code}, where code is LICENCE_EXPIRED, REGISTRATION_EXPIRED or INSURANCE_EXPIRED. |
| SRS-TRP-03 | Trip statuses: assigned, started, completed, cancelled. Allowed moves: assigned to started (driver), started to completed (driver), assigned to cancelled (fleet manager). Any other move gives 409 TRIP_INVALID_STATE. |
| SRS-TRP-04 | Start re-checks the three documents against today's Dhaka date. On failure: 422 TRIP_BLOCKED as above, and one blocked_start event is stored for the driver. |
| SRS-TRP-05 | Start is rejected with 409 DRIVER_BUSY or TRUCK_BUSY if the driver or the truck already has a started trip. |
| SRS-TRP-06 | started_at and completed_at are stored in UTC and returned in ISO 8601 with offset +06:00. |

### 4.3 Mobile API

| ID | Requirement |
|---|---|
| SRS-MOB-01 | GET /mobile/v1/me returns {driver, licence: {expiry_date, valid_today, days_to_expiry}, trips: [assigned and started trips with truck plate and each truck document's expiry and validity today], server_date_dhaka}. |
| SRS-MOB-02 | POST /mobile/v1/trips/{id}/start and /complete require Idempotency-Key; missing gives 400 IDEMPOTENCY_KEY_REQUIRED; reuse with a different request gives 409 IDEMPOTENCY_KEY_REUSED. |
| SRS-MOB-03 | A replayed request returns the stored status code and body, with response header Idempotent-Replayed: true. |
| SRS-MOB-04 | Mobile error messages are in the driver's language; back-office errors are in English. All errors have {code, message, details}. |

### 4.4 Templates

| ID | Requirement |
|---|---|
| SRS-TPL-01 | Template: key (unique per company, lowercase letters, digits, hyphen), subject_en, body_en, subject_bn, body_bn, all required and non-empty. |
| SRS-TPL-02 | Allowed placeholders: driver_name, licence_number, licence_expiry, company_name, fact_value, window_days, letter_date. |
| SRS-TPL-03 | Any other {{name}} or an unmatched {{ or }} gives 422 TEMPLATE_INVALID with details listing each problem and the text field it is in. |
| SRS-TPL-04 | Dates in letters are written as YYYY-MM-DD in English letters and with Bangla digits in Bangla letters. |

### 4.5 Rules, Dry Run and Run

| ID | Requirement |
|---|---|
| SRS-RUL-01 | CRUD on /api/v1/hr/rules with validation as in D-02 and clash check as in D-03. Deactivation is PATCH {active: false}. |
| SRS-RUL-02 | licence_days_to_expiry = licence_expiry minus today's Dhaka date, in days (0 or less means expired, per D-01). |
| SRS-RUL-03 | blocked_starts = number of the driver's blocked_start events in the last window_days working days (D-08). |
| SRS-RUL-04 | POST /api/v1/hr/rules/{id}/dry-run and POST /api/v1/hr/rules/dry-run (unsaved rule body) return the dry-run report; nothing is written. |
| SRS-RUL-05 | Dry-run report: {rule_summary (plain words, e.g. "Drivers with 3 or more blocked trip starts in the last 30 days get letter 'blocked-starts-warning'; cool-down 30 days"), evaluated_at_dhaka, totals {drivers_checked, matched, would_send, would_skip}, items: [{driver_id, driver_name, language, fact_value, decision (send or skip), reason, preview {subject, body}}]}. |
| SRS-RUL-06 | POST /api/v1/hr/rules/run evaluates all active rules of the company in one write transaction and returns the same shape as the dry run with decision sent_to_outbox or skipped and the created letter ids. |

### 4.6 Outbox and Mail

| ID | Requirement |
|---|---|
| SRS-OUT-01 | Letter: driver, template, rule, language, subject, body (rendered at queue time), to_email, status (pending, sent, failed), attempts, next_attempt_at, last_error, created_at, sent_at. |
| SRS-OUT-02 | POST /api/v1/hr/outbox/process sends pending letters whose next_attempt_at has passed and returns counts {sent, retry_scheduled, failed}. |
| SRS-OUT-03 | After failed attempt n (n = 1 to 4) the next attempt is scheduled 1, 5, 15, 60 minutes later; after attempt 5 fails the status becomes failed. |
| SRS-OUT-04 | GET /api/v1/hr/letters filters by status and driver. POST /api/v1/hr/letters/{id}/retry moves a failed letter back to pending with attempts reset. |
| SRS-OUT-05 | The default MailSender writes UTF-8 .eml files to MAIL_OUTPUT_DIR. MAIL_FAIL_MODE=always makes it fail, for testing. |

### 4.7 Lists, Search and Logging

| ID | Requirement |
|---|---|
| SRS-LST-01 | Every list endpoint accepts page (from 1), page_size (default 20, max 100) and sort (a field name, prefixed by - for descending, from an allow-list per resource) and returns {items, page, page_size, total}. |
| SRS-LST-02 | Filters: trips by status, driver_id, planned_from, planned_to; letters by status, driver_id; rules by active. |
| SRS-LST-03 | q searches drivers by full name and trucks by plate number, case-insensitive for English, exact characters for Bangla (Unicode text compared as stored). |
| SRS-LOG-01 | Each request is logged with method, path template, status, duration, user id and company id. Passwords, tokens, names, emails, phone numbers, letter text and request bodies are never logged. |

### 4.8 API Documentation

| ID | Requirement |
|---|---|
| SRS-DOC-01 | Every endpoint has an OpenAPI example: a request example for each request body and at least one success and one error response example. The examples appear in Swagger (/docs) and in the committed docs/api/openapi.json. |

## 5. External Interface Summary

| Method | Path | Role |
|---|---|---|
| POST | /api/v1/auth/login | staff |
| GET, POST | /api/v1/trucks | fleet_manager |
| GET, PATCH | /api/v1/trucks/{id} | fleet_manager |
| GET, POST | /api/v1/drivers | GET: fleet_manager, hr_officer; POST: fleet_manager |
| GET, PATCH | /api/v1/drivers/{id} | GET: fleet_manager, hr_officer; PATCH: fleet_manager |
| GET, POST | /api/v1/trips | fleet_manager |
| GET | /api/v1/trips/{id} | fleet_manager |
| POST | /api/v1/trips/{id}/cancel | fleet_manager |
| GET, POST | /api/v1/hr/templates | hr_officer |
| GET, PATCH | /api/v1/hr/templates/{id} | hr_officer |
| GET, POST | /api/v1/hr/rules | hr_officer |
| GET, PATCH | /api/v1/hr/rules/{id} | hr_officer |
| POST | /api/v1/hr/rules/dry-run | hr_officer |
| POST | /api/v1/hr/rules/{id}/dry-run | hr_officer |
| POST | /api/v1/hr/rules/run | hr_officer |
| GET | /api/v1/hr/letters | hr_officer |
| POST | /api/v1/hr/letters/{id}/retry | hr_officer |
| POST | /api/v1/hr/outbox/process | hr_officer |
| POST | /mobile/v1/auth/login | driver |
| GET | /mobile/v1/me | driver |
| POST | /mobile/v1/trips/{id}/start | driver |
| POST | /mobile/v1/trips/{id}/complete | driver |
| GET | /docs, /openapi.json | public |

## 6. Error Codes

| HTTP | Code | When |
|---|---|---|
| 400 | IDEMPOTENCY_KEY_REQUIRED | Mobile action without Idempotency-Key |
| 401 | AUTH_INVALID_CREDENTIALS | Wrong username or password |
| 401 | AUTH_REQUIRED | Missing, invalid or expired token |
| 403 | FORBIDDEN | Role not allowed |
| 404 | NOT_FOUND | Missing record or another company's record |
| 409 | TRIP_INVALID_STATE | Status move not allowed |
| 409 | DRIVER_BUSY / TRUCK_BUSY | Already has a started trip |
| 409 | IDEMPOTENCY_KEY_REUSED | Same key, different request |
| 409 | RULE_CONFLICT | Second active rule for a template |
| 409 | DUPLICATE | Unique field already used in the company |
| 422 | VALIDATION_ERROR | Body or parameter fails validation; details.fields lists each bad field and why |
| 500 | INTERNAL_ERROR | Unexpected failure; no stack trace or internal detail in the body |
| 422 | PLANNED_DATE_IN_PAST | Trip planned before today |
| 422 | TRIP_BLOCKED | One or more documents not valid |
| 422 | TEMPLATE_INVALID | Placeholder or text problem |

## 7. Data Model

| Table | Key columns |
|---|---|
| companies | id, name |
| users | id, company_id, username (unique), password_hash, role, driver_id (nullable) |
| trucks | id, company_id, plate_number, registration_expiry, insurance_expiry |
| drivers | id, company_id, full_name, phone, email, language, licence_number, licence_expiry |
| trips | id, company_id, truck_id, driver_id, origin, destination, planned_date, status, created_at, started_at, completed_at, cancelled_at |
| blocked_start_events | id, company_id, driver_id, trip_id, occurred_at, failures (JSON) |
| idempotency_records | id, company_id, user_id, key, request_hash, status_code, response_body, created_at; unique (user_id, key) |
| letter_templates | id, company_id, key, subject_en, body_en, subject_bn, body_bn, updated_at |
| letter_rules | id, company_id, name, fact, op, value, window_days, template_id, cooldown_days, active, created_at, updated_at |
| letters | id, company_id, driver_id, template_id, rule_id, language, subject, body, to_email, status, attempts, next_attempt_at, last_error, created_at, sent_at |

## 8. Non-Functional Requirements
See requirements.md section 6 (NFR-01 to NFR-10). Configuration comes from environment variables, all listed in the committed .env.example: DATABASE_URL, JWT_SECRET, JWT_EXPIRES_MINUTES, MAIL_OUTPUT_DIR, MAIL_FAIL_MODE, LOG_LEVEL. The schema is created with `alembic upgrade head`, then the seed command loads invented data. The OpenAPI document is exported to docs/api/openapi.json and a test checks it matches the app.

## 9. Assumptions

| ID | Assumption |
|---|---|
| A-01 | The detailed spec linked from the brief was not available; this SRS is based on the brief and the recorded answers |
| A-02 | Each truck and driver belongs to one company; one depot needs no location model |
| A-03 | Every driver has an email address; letters go to drivers only |
| A-04 | Idempotency records are kept indefinitely; purging is out of scope |
| A-05 | Users and companies are created by the seed command; there is no user administration API |

# Product Requirements Document (PRD) - Acme Fleet and HR Letters API

BMAD agent: John (Product Manager)

| Field | Value |
|---|---|
| Product | Acme Fleet and HR Letters API |
| Author | John (BMAD PM) for Kashfia |
| Date | 2026-12-11 |
| Status | Amended 2026-12-14 for the HR module common instructions; draft for approval |
| Inputs | docs-input/hr-question-paper-project-3.md, requirements.md, brd.md |

## 1. Executive Summary

The API is the product. It gives fleet managers a safe way to assign trips, gives drivers a phone API that is safe to retry on a bad network, and gives HR officers rules-as-data that send correct English or Bangla warning letters once, with a dry run they can read. Each client company sees only its own data.

## 2. Success Criteria

| ID | Metric | Target |
|---|---|---|
| M-01 | Trips assigned or started with an expired document | 0 |
| M-02 | Duplicate trips or duplicate starts caused by retries | 0 |
| M-03 | Cross-company records returned by any endpoint | 0 |
| M-04 | Letters sent twice inside a cool-down | 0 |
| M-05 | Letters a driver cannot read (wrong language) | 0 |
| M-06 | Mobile screens needing more than one call | 0 |

## 3. Users

| User | Goal | Channel |
|---|---|---|
| Fleet manager | Assign a safe truck and driver to a trip; see why an assignment is blocked | /api/v1 |
| HR officer | Write templates and rules, check them with a dry run, send letters, see failures | /api/v1 |
| Driver | See today's trips and document status; start and complete trips reliably | /mobile/v1 |

Personas are detailed in the User Stories stage.

## 4. User Journeys

### J-01 Fleet manager assigns a trip
1. Logs in, gets a token.
2. Lists trucks and drivers; sees expiry dates.
3. Posts a trip with truck, driver, route and planned date.
4. If any document is not valid on the planned date, gets 422 TRIP_BLOCKED listing each failing document and its expiry date; otherwise the trip is assigned.

### J-02 Driver starts and completes a trip on a weak signal
1. Opens the app: one call to GET /mobile/v1/me shows profile, document status and trips.
2. Taps Start: the phone sends POST /mobile/v1/trips/{id}/start with a new Idempotency-Key.
3. The signal drops; the phone retries with the same key and gets the same answer. Only one start happens.
4. If a document expired, the driver sees a message in their language, ready to show as it is.
5. Taps Complete, with the same retry safety.

### J-03 HR officer sets up a letter rule
1. Creates a template with English and Bangla subject and body using allowed placeholders.
2. Creates a rule, e.g. "blocked_starts >= 3 in 30 days, cool-down 30 days".
3. Runs a dry run and reads who would get a letter, who would be skipped and why, and the letter text.
4. Runs the rules; letters are queued in each driver's language.
5. Processes the outbox; failed mails are retried; HR sees letters that finally failed and can retry them.

## 5. Features and Priority

| ID | Feature | Priority | Brief item |
|---|---|---|---|
| F-01 | Login and JWT for staff and drivers | Must | 03 |
| F-02 | Company isolation on every record and query | Must | 03 |
| F-03 | Trucks and drivers management | Must | 01 |
| F-04 | Expiry checks at assignment and start (Dhaka time) | Must | 01 |
| F-05 | Trip assign, cancel, start, complete | Must | 01, 02 |
| F-06 | Idempotent mobile actions | Must | 02 |
| F-07 | Mobile home in one call | Must | 02 |
| F-08 | Localised error messages (en, bn) | Must | UX |
| F-09 | Bilingual safe templates | Must | 04, 06 |
| F-10 | Rules as data with validation and clash check | Must | 04 |
| F-11 | Dry run of saved or draft rule | Must | 05 |
| F-12 | Rule run with cool-down | Must | 04 |
| F-13 | Outbox with retry and failed-letter view | Must | 04 |
| F-14 | Swagger with examples | Must | UX |
| F-15 | Migrations and seed data | Must | All |
| F-16 | Paged, sorted and filtered lists; Bangla and English search | Must | Instructions |
| F-17 | Committed OpenAPI document (docs/api/openapi.json) | Must | Instructions |

## 6. Product Scope

**MVP (this delivery)**: F-01 to F-17.

**Later (not now)**: real SMTP; in-app scheduler; user administration; more rule facts (late trips, incidents); letter history on the mobile API; token refresh.

**Never (brief out of scope)**: mobile app, GPS, fuel, maintenance, bulk downloads.

## 7. Non-Functional Requirements (summary)

Python 3.13, FastAPI, SQLite with Alembic migrations; Asia/Dhaka for all date rules; working days (Sunday to Thursday) for rule day counts; no personal data in logs; UTF-8 Bangla end to end; versioned paths /api/v1 and /mobile/v1; salted password hashes and signed, expiring JWTs; tests named after each acceptance criterion, coverage report and a clean linter, run by one command. Full list in requirements.md section 6.

## 8. Open Questions

None. Decisions the brief left open are recorded with reasons in srs.md section 3.

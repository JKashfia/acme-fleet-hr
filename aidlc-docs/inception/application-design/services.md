# Services and Orchestration

Each request goes through a router. The router resolves its dependencies (session, current user, clock), calls one service function, and returns its result. Services raise AppError, and the core handler turns it into the error body. Each request runs in one database transaction, which commits on success and rolls back on error. Idempotent mobile actions are the one exception, described below.

## Service Catalogue

| Service | Component | Called by | Transaction |
|---|---|---|---|
| Auth service | C-02 | Staff and mobile login routes | Read only |
| Fleet service | C-03 | Truck and driver routes | One per request |
| Trip service | C-04 | Trip routes (staff), mobile routes | One per request |
| Idempotency service | C-05 | Mobile start and complete routes | Wraps the trip action in one transaction |
| Mobile home service | C-06 | GET /mobile/v1/me | Read only |
| Template service | C-07 | Template routes; rules and letters services | One per request |
| Rule service | C-08 | Rule, dry-run and run routes | Dry run read only; run one write transaction |
| Letter and outbox service | C-09 | Letter, retry and outbox routes; rule run | One per request; one per letter during outbox processing |

## Orchestration Flows

### F-01 Assign a trip (US-02)
1. Router: require_role(fleet_manager) gives CurrentUser; clock gives now.
2. Trip service: today = dhaka_date(now); refuse planned_date before today (422 PLANNED_DATE_IN_PAST).
3. Fleet repository: get truck and driver with company_id; 404 naming the field if either is missing.
4. Fleet documents: check_documents(driver, truck, planned_date); any failure gives 422 TRIP_BLOCKED with every failure.
5. Trip repository: insert trip with status assigned; commit; 201.

### F-02 Start a trip with idempotency (US-04)
1. Router: require_role(driver); read the Idempotency-Key header; compute request_hash(method, path, body).
2. Idempotency service, inside one transaction:
   - no key: 400 IDEMPOTENCY_KEY_REQUIRED (not stored);
   - (user, key) found with the same hash: return the stored status and body with Idempotent-Replayed: true;
   - found with a different hash: 409 IDEMPOTENCY_KEY_REUSED;
   - not found: run the action.
3. Action = trip service start_trip: load the driver's own trip (404 otherwise); check status (409); check busy driver and truck (409); check documents on dhaka_date(now).
   - Documents fail: record one blocked-start event, and the result is 422 TRIP_BLOCKED with the message in the driver's language.
   - Documents pass: status started, started_at = now (UTC).
4. The idempotency service stores the result (success or the 422 error body) and commits with the trip change or blocked-start event. A second request with the same key replays it, so a blocked start is counted once.
5. Complete follows the same flow with complete_trip.

### F-03 Mobile home (US-03)
1. Router: require_role(driver).
2. Mobile home service: load the driver, their assigned and started trips with trucks (all filtered by company_id and driver_id), and compute validity on dhaka_date(now). One response.

### F-04 Dry run (US-07)
1. Router: require_role(hr_officer); a saved rule (by id, company-scoped) or a draft body validated by RuleCondition.
2. Rule service: for each driver of the company, evaluator.fact_value, then matches, then decide (cool-down from the letters repository), then render the preview in the driver's language.
3. Nothing is written; the session is rolled back at the end as a safeguard.

### F-05 Run all rules (US-07)
1. Router: require_role(hr_officer).
2. Rule service: begin one write transaction (SQLite BEGIN IMMEDIATE, so two runs cannot interleave); for each active rule and each driver, decide; for send decisions, letters service queue_letter; commit; return the report with letter ids.

### F-06 Process the outbox (US-08)
1. Router: require_role(hr_officer); the MailSender comes from a dependency (EmlFileMailSender by default, a fake in tests).
2. Letters service: select pending letters with next_attempt_at at or before now. For each: send; on success status sent and sent_at; on MailError attempts + 1, last_error, next_attempt_at from next_attempt_delay or status failed. Commit per letter, so one failure does not undo others.

### F-07 Login (US-05)
1. Auth service: find the user by username; verify the password; check the role matches the login route (staff or driver); otherwise 401 AUTH_INVALID_CREDENTIALS.
2. Create the token with user id, role, company id, driver id and an expiry.

## Cross-Cutting Services

| Concern | Where | How |
|---|---|---|
| Company isolation | Auth dependency + every repository | company_id from the token passed explicitly to every repository function (Q2 A) |
| Role checks | require_role on every route | 403 FORBIDDEN |
| Error body and language | core.errors + core.i18n | {code, message, details}; mobile routes use the driver's language, staff routes English |
| Time | core.clock + core.dates | Clock injected; Dhaka date for rules; UTC stored |
| Logging | core.logging middleware | Ids, codes and timings only |
| OpenAPI examples | Pydantic model config and route responses | Request examples and success and error response examples per route; exported to docs/api/openapi.json |

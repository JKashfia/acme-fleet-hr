# Integration Test Instructions

## Purpose
There is one unit (acme-api), so integration here means the parts working together through real HTTP calls: routers, auth, services, repositories, the SQLite database built by the Alembic migration, the idempotency store and the mail sender. The API tests in tests/api do this in-process with FastAPI's TestClient; no server or other service is needed.

## Test Scenarios

### Scenario 1: Auth and every protected route
- **Tests**: tests/api/test_auth.py, tests/api/test_access.py
- **Expected**: 401 without a valid token; 403 for a wrong role on every staff and mobile route; 404 for another company's record.

### Scenario 2: Fleet to trips (documents block unsafe trips)
- **Tests**: tests/api/test_fleet.py, tests/api/test_trips.py
- **Expected**: a trip is refused when a document is not valid on the planned date, listing each failing document; lists are paged, sorted, filtered and scoped to the company.

### Scenario 3: Mobile, idempotency and trips
- **Tests**: tests/api/test_mobile_home.py, tests/api/test_mobile_trips.py
- **Expected**: a retried start or complete returns the stored answer with Idempotent-Replayed: true and acts once; a blocked start is counted once; messages are in the driver's language; times are stored in UTC and returned with +06:00.

### Scenario 4: Templates, rules, letters and outbox
- **Tests**: tests/api/test_hr_templates.py, tests/api/test_hr_rules.py, tests/api/test_hr_letters.py
- **Expected**: invalid templates and rules are refused, naming the field; a dry run writes nothing; a run queues each letter once per cool-down in the driver's language; the outbox writes UTF-8 .eml files and retries after 1, 5, 15 and 60 minutes, then marks the letter failed.

### Scenario 5: Platform and seed
- **Tests**: tests/api/test_platform.py, tests/api/test_seed.py
- **Expected**: logs hold no personal data; a crash answers 500 without a trace; the committed docs/api/openapi.json matches the app and every operation has examples; the seed creates usable companies, users and sample data.

## Setup Integration Test Environment

### 1. Start Required Services
Nothing to start. tests/conftest.py builds a SQLite database once per run with the Alembic migration and copies it for each test. It fixes the clock at 2026-12-14 10:00 Dhaka time and replaces the mail sender with an in-memory fake. The .eml test uses the real sender in a temporary folder.

### 2. Configure Service Endpoints
Not needed: the tests call the app in-process, set their own JWT_SECRET and ignore .env.

## Run Integration Tests

### 1. Execute Integration Test Suite
```bash
python -m pytest tests/api
```
```powershell
.\.venv\Scripts\python.exe -m pytest tests/api
```

### 2. Verify Service Interactions
- **Expected**: 87 API tests pass.
- **Logs**: pytest captures them and shows them only for a failing test.

### 3. Cleanup
Nothing to clean: each test's database and mail folder are in pytest's temporary folders.

## Manual Check Against a Running Server (optional)
After Setup and Usage in README.md:
1. Log in as hr.meghna.
2. POST /api/v1/hr/rules/run.
3. POST /api/v1/hr/outbox/process.
4. Open the .eml files in mail_out/.
5. Log in as driver.meghna.bn and GET /mobile/v1/me.

# Performance Test Instructions

## Purpose
Check NFR-08: with the real data volume (80 trucks, 110 drivers), typical requests respond within 300 ms on a developer laptop. The load is small and steady (one depot), so a timing check of the main endpoints is enough; stress testing is out of scope.

## Performance Requirements
- **Response time**: under 300 ms for typical requests (NFR-08)
- **Throughput and concurrent users**: not specified; a single office and about 110 drivers
- **Error rate**: no errors during the check

## Setup Performance Test Environment

### 1. Prepare Test Environment
Use a separate database so your data is not changed:
```powershell
$env:DATABASE_URL = "sqlite:///./perf.db"
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m app.seed
.\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8765 --no-access-log
```

### 2. Configure Test Parameters
- **Requests**: 30 per read endpoint, 10 for login and the rule run, sent one after another
- **Users**: manager.meghna, hr.meghna and driver.meghna.bn from the seed

## Run Performance Tests

### 1. Execute the Timing Check
Time each request with httpx (installed with requirements-dev.txt) and record the median; record the 95th percentile where you need it.

### 2. Results (2026-12-15, Windows laptop, Python 3.13.17)

| Request | Calls | Median | 95th percentile |
|---|---|---|---|
| GET /api/v1/trucks, page_size 100 | 30 | 3.7 ms | 4.5 ms |
| GET /api/v1/drivers?q= (Bangla name) | 30 | 3.4 ms | not recorded |
| GET /api/v1/trips?status=assigned | 30 | 3.5 ms | not recorded |
| GET /mobile/v1/me | 30 | 3.6 ms | not recorded |
| POST /api/v1/hr/rules/{id}/dry-run | 30 | 7.8 ms | not recorded |
| POST /api/v1/hr/rules/run | 10 | 28.5 ms | not recorded |
| POST /api/v1/auth/login | 10 | 65 ms | not recorded |

No request returned an error. Login is the slowest by design: password hashing is deliberately slow (PBKDF2-SHA256).

### 3. Analyze Performance Results
- **Response time**: all well under 300 ms.
- **Bottlenecks**: none at this volume. The rule run checks each driver one by one; at many thousands of drivers it would need grouped queries.
- **Cleanup**: stop the server and delete perf.db and mail_out/.

# Acme Fleet and HR Letters API

A REST API for Acme Logistics, which runs 80 trucks and 110 drivers for three client companies.

- **Fleet managers** keep trucks and drivers with their document expiry dates and assign trips. A trip is refused when the driver's licence or the truck's registration or insurance is not valid on the planned date, and every failing document is listed.
- **Drivers** use a versioned mobile API under `/mobile/v1`. One call returns their profile, document status and trips. They start and complete trips with an `Idempotency-Key` header, so a retry on a weak signal never acts twice. Errors come in the driver's language, English or Bangla.
- **HR officers** write bilingual letter templates and rules that are stored as data. They dry-run a rule to see who would get a letter, then run all rules. Each driver gets each letter at most once per cool-down, counted in working days (Sunday to Thursday). Letters go to an outbox that retries failed sends.

Built with Python 3.13, FastAPI, SQLAlchemy and SQLite, with Alembic migrations. There is no Docker and no frontend. Times are stored in UTC and shown in Dhaka time (+06:00).

## Setup

You need Python 3.13. Each step shows the `make` command first, then the plain Windows PowerShell command. Run everything from the repository folder.

1. Create a virtual environment and install the dependencies.

   With make (Linux or macOS):

   ```bash
   python3.13 -m venv .venv
   . .venv/bin/activate
   make install
   ```

   PowerShell:

   ```powershell
   py -3.13 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
   ```

2. Copy `.env.example` to `.env`, then fill in `JWT_SECRET` (at least 32 characters) and `SEED_PASSWORD` (the password every seed user gets). Never commit `.env`.

   With make (Linux or macOS):

   ```bash
   cp .env.example .env
   python -c "import secrets; print(secrets.token_urlsafe(48))"
   ```

   PowerShell:

   ```powershell
   Copy-Item .env.example .env
   .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
   ```

   Paste the printed value after `JWT_SECRET=` in `.env`, and choose a value for `SEED_PASSWORD`.

3. Create the database, then load the sample data. The seed prints the usernames it created.

   | Step | make | PowerShell |
   |---|---|---|
   | Migrate | `make migrate` | `.\.venv\Scripts\python.exe -m alembic upgrade head` |
   | Seed | `make seed` | `.\.venv\Scripts\python.exe -m app.seed` |

## Usage

Start the server:

| make | PowerShell |
|---|---|
| `make run` | `.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --no-access-log` |

Open http://127.0.0.1:8000/docs to try every endpoint. Click **Authorize** and paste a token from a login call. The same document is committed as `docs/api/openapi.json`; refresh it after changing a route with `make openapi` or `.\.venv\Scripts\python.exe -m app.export_openapi`.

Every seed user's password is your `SEED_PASSWORD`. Each company has the same four logins; Meghna Traders' are:

| Role | Username | Log in at |
|---|---|---|
| Fleet manager | `manager.meghna` | `POST /api/v1/auth/login` |
| HR officer | `hr.meghna` | `POST /api/v1/auth/login` |
| Driver who reads Bangla | `driver.meghna.bn` | `POST /mobile/v1/auth/login` |
| Driver who reads English | `driver.meghna.en` | `POST /mobile/v1/auth/login` |

The other companies use `padma` and `jamuna` in place of `meghna`. Each user sees only their own company's records.

Example in PowerShell: log in as the HR officer, run all rules, then send the queued letters.

```powershell
$login = @{ username = "hr.meghna"; password = "your SEED_PASSWORD" } | ConvertTo-Json
$token = (Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/auth/login -ContentType "application/json" -Body $login).access_token
$headers = @{ Authorization = "Bearer $token" }
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/hr/rules/run -Headers $headers
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/hr/outbox/process -Headers $headers
```

Letters are written as UTF-8 `.eml` files to the `mail_out` folder (`MAIL_OUTPUT_DIR`). Set `MAIL_FAIL_MODE=always` in `.env` to make every send fail, to watch the retries at 1, 5, 15 and 60 minutes.

## Test

The tests use a fresh migrated database for each test and a clock fixed at 2026-12-14 in Dhaka. They do not need `.env`. Each run prints a coverage report and also writes `coverage.xml` and `htmlcov/index.html`.

| Check | make | PowerShell |
|---|---|---|
| All tests with coverage | `make test` | `.\.venv\Scripts\python.exe -m pytest` |
| Linter | `make lint` | `.\.venv\Scripts\python.exe -m ruff check .` |
| Dependency audit | `make audit` | `.\.venv\Scripts\python.exe -m pip_audit -r requirements.txt` |

Each test is named after its acceptance criterion; the checkpoints are listed in `aidlc-docs/inception/user-stories/qa-checkpoints.md`.

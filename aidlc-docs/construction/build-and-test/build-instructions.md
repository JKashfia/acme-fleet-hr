# Build Instructions

Python needs no compile step: "building" means installing the pinned dependencies, creating the database with the migration, and checking the app starts. Each step gives the make command (Linux or macOS) and the plain Windows PowerShell command.

## Prerequisites
- **Runtime**: Python 3.13 (checked with 3.13.17), pip
- **Dependencies**: requirements.txt (FastAPI 0.168.1, uvicorn 0.57.0, SQLAlchemy 2.1.10, Alembic 1.20.1, pydantic 2.14.4, pydantic-settings 2.16.4, PyJWT 2.15.1, tzdata 2026.6); requirements-dev.txt adds pytest 9.2.0, pytest-cov 7.1.0, httpx 0.29.0, ruff 0.17.7, pip-audit 2.10.1, openpyxl 3.1.5
- **Environment variables** (in .env, listed in .env.example): DATABASE_URL, JWT_SECRET (at least 32 characters), JWT_EXPIRES_MINUTES, MAIL_OUTPUT_DIR, MAIL_FAIL_MODE, LOG_LEVEL, SEED_PASSWORD
- **System**: Windows, Linux or macOS; no Docker, no database server (SQLite file); about 200 MB of disk for the virtual environment

## Build Steps

### 1. Install Dependencies
```bash
python3.13 -m venv .venv
. .venv/bin/activate
make install
```
```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

### 2. Configure Environment
```bash
cp .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(48))"
```
```powershell
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
```
Put the printed value after JWT_SECRET= and choose a SEED_PASSWORD in .env. The tests do not need .env.

### 3. Create the Database and Load Sample Data
```bash
make migrate
make seed
```
```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m app.seed
```

### 4. Verify Build Success
```bash
make run
```
```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --no-access-log
```
- **Expected output**: the migration reports the upgrade to revision 0001; the seed prints "Seed data loaded" and the 12 usernames; the server starts and http://127.0.0.1:8000/docs lists 31 operations.
- **Build artifacts**: the SQLite file named in DATABASE_URL (acme.db by default), mail_out/ once letters are sent. Both are git-ignored.
- **Acceptable warning**: pytest prints one StarletteDeprecationWarning about httpx in the test client; it does not affect the app or the results.

## Troubleshooting

### Install fails with dependency errors
- **Cause**: a Python version other than 3.13, or no network access to PyPI.
- **Solution**: check `python --version` inside the virtual environment, delete .venv, create it again with Python 3.13 and rerun the install.

### The app refuses to log anyone in
- **Cause**: JWT_SECRET is empty or shorter than 32 characters.
- **Solution**: generate a value as in step 2 and restart the server.

### The seed command stops
- **Cause**: SEED_PASSWORD is empty, or the database has not been migrated.
- **Solution**: set SEED_PASSWORD in .env and run the migration first. Running the seed again on a seeded database adds nothing.

# Build and Test Summary

Checked on 2026-12-15 against commit 4e2dbee, cloned into an empty folder (no .venv, no .env, no caches), as the course checker does.

## Build Status
- **Build tool**: pip with pinned requirements; Alembic for the database
- **Build status**: Success
- **Build artifacts**: virtual environment; SQLite database from migration 0001 (10 tables); seed data (3 companies, 80 trucks, 110 drivers, 12 logins)
- **Build time**: install 47 s; migration and seed a few seconds

## Test Execution Summary

### Unit Tests
- **Total tests**: 15
- **Passed**: 15
- **Failed**: 0
- **Status**: Pass

### Integration (API) Tests
- **Total tests**: 87
- **Passed**: 87
- **Failed**: 0
- **Status**: Pass

### Whole Suite
- **Total tests**: 102 (all 98 QA checkpoints by name, plus 4 named after SRS requirements)
- **Passed**: 102; **Failed**: 0
- **Coverage**: 94% of app/ (required: at least 80%); reports in coverage.xml and htmlcov/
- **Time**: about 22 s

### Performance Tests
- **Response time**: every typical request under 35 ms median; login 65 ms (Target: under 300 ms, NFR-08)
- **Error rate**: 0 (Target: 0)
- **Status**: Pass

### Additional Tests
- **Linter (ruff)**: Pass, no errors
- **Dependency audit (pip-audit)**: Pass, no known vulnerabilities
- **Security checks**: Pass (see security-test-instructions.md)
- **Contract tests**: Pass: the committed docs/api/openapi.json equals the app's document, and all 31 operations have request, success and error examples (QA-94, QA-96)
- **E2E tests**: N/A, no frontend. The performance run used a seeded database on a live server: the driver home screen, Bangla driver search, rule dry run and rule run all answered without errors.

## Overall Status
- **Build**: Success
- **All tests**: Pass
- **Ready for Operations**: Yes

## Known Notes
- pytest prints one StarletteDeprecationWarning about httpx in the test client; results are unaffected.
- Public holidays are not modelled in working days (SRS D-08).

## Next Steps
Ready to proceed to the Operations phase. In this project Operations is a placeholder, so the next step is handing in: tick the remaining SUBMISSION.md box (repo is public), commit, push, and send the repo link to the trainer.

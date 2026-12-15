# Unit Test Execution

Unit tests check the business rules without HTTP: dates and working days, cool-down, template checks and rendering, rule conditions and operators, the retry schedule, the request hash, password hashing and the message catalogue.

## Run Unit Tests

### 1. Execute All Unit Tests
```bash
python -m pytest tests/unit
```
```powershell
.\.venv\Scripts\python.exe -m pytest tests/unit
```
`make test` (or `.\.venv\Scripts\python.exe -m pytest`) runs these together with the API tests.

### 2. Review Test Results
- **Expected**: 15 unit tests pass, 0 failures (13 named after QA checkpoints, plus test_every_error_code_has_english_and_bangla_message and test_mail_fail_mode_always_makes_every_send_fail).
- **Test coverage**: the whole suite reports 94% of app/ (required: at least 80%).
- **Test report location**: terminal summary with missing lines; coverage.xml; htmlcov/index.html.

| File | Checkpoints |
|---|---|
| tests/unit/test_dates.py | QA-80 to QA-83 |
| tests/unit/test_template_engine.py | QA-84 to QA-86 |
| tests/unit/test_rules.py | QA-69, QA-87, QA-88 |
| tests/unit/test_outbox.py | QA-89 |
| tests/unit/test_idempotency_hash.py | QA-90 |
| tests/unit/test_security.py | QA-91 |
| tests/unit/test_i18n.py | English and Bangla text for all 16 error codes |

### 3. Fix Failing Tests
1. Read the failing test's name: it states the acceptance criterion from qa-checkpoints.md.
2. Rerun one test with `python -m pytest tests/unit/test_dates.py -k cool_down -q`.
3. Fix the code, not the expectation, unless the requirement changed.
4. Rerun the whole suite until every test passes.

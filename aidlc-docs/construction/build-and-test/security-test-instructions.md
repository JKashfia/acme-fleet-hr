# Security Test Instructions

The Security extension was not enabled for this project. These checks cover the course rules and the requirements that touch security.

## Dependency Security Check
```bash
make audit
```
```powershell
.\.venv\Scripts\python.exe -m pip_audit -r requirements.txt
```
- **Expected**: "No known vulnerabilities found". Result on 2026-12-15: no known vulnerabilities.

## Authentication and Authorization (automated)
| Check | Test |
|---|---|
| Wrong password gives 401 | tests/api/test_auth.py: test_login_with_wrong_password_returns_401 |
| Expired token gives 401 | tests/api/test_access.py: test_expired_token_returns_401 |
| Driver token on a staff route gives 403 | tests/api/test_access.py: test_driver_token_on_staff_route_returns_403 |
| Fleet manager and HR officer cannot use each other's routes | tests/api/test_access.py: test_staff_roles_cannot_use_each_others_routes |
| Every driver route is under /mobile/v1 and refuses staff | tests/api/test_access.py: test_driver_routes_are_under_mobile_v1 |
| Another company's records give 404 | test_other_company_truck_returns_404, test_update_other_company_truck_returns_404, test_cancel_other_company_trip_returns_404, test_start_other_drivers_trip_returns_404, test_letters_list_is_company_scoped, test_run_evaluates_only_callers_company |
| company_id in a request body is ignored | tests/api/test_fleet.py: test_company_id_in_body_is_ignored |
| Passwords are salted hashes | tests/unit/test_security.py: test_password_hash_verifies_and_is_salted |

## Input Validation (automated)
| Check | Test |
|---|---|
| 422 names the bad field | test_create_driver_without_licence_expiry_returns_422_naming_field, test_list_with_bad_sort_or_page_size_returns_422, test_rule_with_unknown_fact_or_operator_returns_422 |
| Templates are text, never code | tests/unit/test_template_engine.py: test_render_does_not_execute_or_rescan_values; test_template_with_unknown_placeholder_returns_422 |
| Same Idempotency-Key with a different request is refused | tests/api/test_mobile_trips.py: test_same_key_with_different_request_returns_409 |

## Data Protection (automated and manual)
| Check | How |
|---|---|
| Logs hold no password, token or personal data | tests/api/test_platform.py: test_logs_hold_no_personal_data_or_tokens |
| A crash answers 500 without a stack trace | tests/api/test_platform.py: test_unexpected_error_returns_500_without_trace |
| Server log while running | make run uses --no-access-log, because uvicorn's access log would print search text. Checked on 2026-12-15 during the performance run: the server wrote no log lines holding personal data. |
| No secret in the repository | .env, database files, mail_out/ and AI tool folders are in .gitignore; JWT_SECRET and SEED_PASSWORD are blank in .env.example |
| Token signing key | JWT_SECRET must be at least 32 characters; the app refuses a shorter one |

# QA Checkpoints - Acme Fleet and HR Letters

BMAD agent: Quinn (QA Engineer)

| Field | Value |
|---|---|
| Project | Acme Logistics - Fleet and HR letters (project-3) |
| Stage | INCEPTION - User Stories |
| Date | 2026-12-14 |
| Inputs | stories.md, srs.md, requirements.md |

These checkpoints are the regression suite. `make test` runs all of them before each push, and every fixed bug adds a checkpoint and a test. Each checkpoint has one test with the name shown. Unit tests (tests/unit) check business rules away from the database and network. API tests (tests/api) call the endpoints through the FastAPI test client with a fresh SQLite database and a fixed clock.

## Gate Criteria

| ID | Gate | Pass condition |
|---|---|---|
| G-01 | All tests pass | `make test` exits 0 |
| G-02 | Coverage | Coverage report written; at least 80% line coverage of the app package |
| G-03 | Linter | `ruff check .` reports no errors; no rule switched off to hide a warning |
| G-04 | OpenAPI file | docs/api/openapi.json equals the app's generated OpenAPI document |
| G-05 | Every endpoint twice | Every endpoint has at least one API test with good input and one with bad input, checking status and body |
| G-06 | Story scenarios | Every Given/When/Then scenario in stories.md has its named test (QA-01 to QA-40) |

## Story Scenario Checkpoints

| QA | Source | Test | Level | Pass condition |
|---|---|---|---|---|
| QA-01 | US-01 #1 | test_create_truck_returns_201_in_callers_company | API | 201; truck company is the caller's |
| QA-02 | US-01 #2 | test_create_truck_with_existing_plate_returns_409 | API | 409 DUPLICATE naming plate_number |
| QA-03 | US-01 #3 | test_create_driver_without_licence_expiry_returns_422_naming_field | API | 422; details.fields contains licence_expiry |
| QA-04 | US-01 #4 | test_search_drivers_by_bangla_name | API | Bangla query returns the driver; name unchanged |
| QA-05 | US-01 #5 | test_hr_officer_can_list_but_not_create_drivers | API | List 200; create 403 |
| QA-06 | US-02 #1 | test_assign_trip_with_valid_documents_returns_201 | API | 201; status assigned |
| QA-07 | US-02 #2 | test_assign_blocked_when_insurance_expires_on_planned_date | API | 422 TRIP_BLOCKED; INSURANCE_EXPIRED 2026-12-20; no trip row |
| QA-08 | US-02 #3 | test_assign_blocked_lists_every_failing_document | API | Both LICENCE_EXPIRED and REGISTRATION_EXPIRED listed |
| QA-09 | US-02 #4 | test_assign_trip_in_past_returns_422 | API | 422 PLANNED_DATE_IN_PAST naming planned_date |
| QA-10 | US-02 #5 | test_cancel_assigned_trip_and_refuse_started_trip | API | Assigned becomes cancelled; started answers 409 |
| QA-11 | US-03 #1 | test_mobile_me_returns_profile_documents_and_trips | API | One response with profile, licence, trips with truck documents, server_date_dhaka |
| QA-12 | US-03 #2 | test_mobile_me_licence_expiring_today_is_not_valid | API | valid_today false; days_to_expiry 0 |
| QA-13 | US-03 #3 | test_mobile_me_uses_dhaka_date_after_midnight | API | server_date_dhaka 2026-12-15 at 18:30 UTC on 2026-12-14 |
| QA-14 | US-03 #4 | test_mobile_me_shows_only_own_trips | API | No other driver's trips |
| QA-15 | US-03 #5 | test_mobile_me_without_token_returns_401 | API | 401 AUTH_REQUIRED |
| QA-16 | US-04 #1 | test_driver_starts_assigned_trip | API | 200; status started |
| QA-17 | US-04 #2 | test_start_retry_with_same_key_replays_response | API | Same body; Idempotent-Replayed true; one start |
| QA-18 | US-04 #3 | test_blocked_start_message_in_bangla_and_counted_once | API | Same 422 twice; Bangla message; one blocked-start event |
| QA-19 | US-04 #4 | test_same_key_with_different_request_returns_409 | API | 409 IDEMPOTENCY_KEY_REUSED; trip unchanged |
| QA-20 | US-04 #5 | test_driver_completes_started_trip | API | 200; status completed |
| QA-21 | US-05 #1 | test_staff_login_returns_token_with_role_and_company | API | 200; token, role, company id |
| QA-22 | US-05 #2 | test_login_with_wrong_password_returns_401 | API | 401 AUTH_INVALID_CREDENTIALS; message does not say which part was wrong |
| QA-23 | US-05 #3 | test_other_company_truck_returns_404 | API | 404 NOT_FOUND |
| QA-24 | US-05 #4 | test_truck_list_is_paged_and_company_scoped | API | 5 items, total 25, none from company B |
| QA-25 | US-05 #5 | test_driver_token_on_staff_route_returns_403 | API | 403 FORBIDDEN |
| QA-26 | US-06 #1 | test_create_bilingual_template_returns_201 | API | 201 |
| QA-27 | US-06 #2 | test_template_with_unknown_placeholder_returns_422 | API | 422 TEMPLATE_INVALID naming body_bn and salary; not saved |
| QA-28 | US-06 #3 | test_template_without_bangla_body_returns_422 | API | 422 naming body_bn |
| QA-29 | US-06 #4 | test_rule_blocked_starts_without_window_returns_422 | API | 422 naming condition.window_days |
| QA-30 | US-06 #5 | test_second_active_rule_for_same_template_returns_409 | API | 409 RULE_CONFLICT naming the existing rule |
| QA-31 | US-07 #1 | test_dry_run_reports_send_with_bangla_preview_and_stores_nothing | API | Summary in plain words; Karim send, fact 3, Bangla preview; letter count unchanged |
| QA-32 | US-07 #2 | test_run_queues_one_letter_in_driver_language | API | One pending Bangla letter; letter id in report |
| QA-33 | US-07 #3 | test_run_skips_driver_inside_cool_down | API | Skipped; reason names 2027-01-25; no new letter |
| QA-34 | US-07 #4 | test_blocked_starts_window_counts_working_days | API | Fact value 2 |
| QA-35 | US-07 #5 | test_dry_run_of_unsaved_rule_saves_nothing | API | Report returned; rule and letter counts unchanged |
| QA-36 | US-08 #1 | test_process_outbox_sends_bangla_letter_as_utf8_eml | API | Status sent; .eml decodes as UTF-8 with the same Bangla text |
| QA-37 | US-08 #2 | test_failed_send_schedules_retry_after_one_minute | API | Pending; attempts 1; next attempt +1 minute; last_error set |
| QA-38 | US-08 #3 | test_fifth_failed_send_marks_letter_failed | API | Status failed; attempts 5 |
| QA-39 | US-08 #4 | test_list_failed_letters_filtered_by_status | API | Exactly the two failed letters |
| QA-40 | US-08 #5 | test_retry_failed_letter_sends_it | API | Pending with attempts 0, then sent |

## Edge Case Checkpoints (moved out of the stories)

| QA | Story | Checkpoint | Test | Level | Pass condition |
|---|---|---|---|---|---|
| QA-41 | US-01 | The same plate may exist in another company | test_same_plate_allowed_in_other_company | API | 201 |
| QA-42 | US-01 | Duplicate licence number in the company | test_create_driver_with_existing_licence_number_returns_409 | API | 409 DUPLICATE naming licence_number |
| QA-43 | US-01 | Language other than en or bn | test_create_driver_with_unknown_language_returns_422 | API | 422 naming language |
| QA-44 | US-01 | Update another company's truck | test_update_other_company_truck_returns_404 | API | 404; truck unchanged |
| QA-45 | US-01 | Search trucks by plate | test_search_trucks_by_plate | API | Matching truck only |
| QA-46 | US-02 | Truck of another company in a trip | test_assign_with_other_company_truck_returns_404_naming_truck_id | API | 404 naming truck_id; no trip |
| QA-47 | US-02 | Trip list filters | test_trip_list_filters_by_status_driver_and_dates | API | Only matching trips |
| QA-48 | US-02 | Cancel another company's trip | test_cancel_other_company_trip_returns_404 | API | 404 |
| QA-49 | US-03 | Driver with no trips | test_mobile_me_with_no_trips_returns_empty_list | API | trips is empty; 200 |
| QA-50 | US-04 | Missing Idempotency-Key | test_start_without_idempotency_key_returns_400 | API | 400 IDEMPOTENCY_KEY_REQUIRED; trip unchanged |
| QA-51 | US-04 | Driver already has a started trip | test_start_when_driver_busy_returns_409 | API | 409 DRIVER_BUSY |
| QA-52 | US-04 | Truck already on a started trip | test_start_when_truck_busy_returns_409 | API | 409 TRUCK_BUSY |
| QA-53 | US-04 | Starting another driver's trip | test_start_other_drivers_trip_returns_404 | API | 404 |
| QA-54 | US-04 | Completing a trip that is only assigned | test_complete_assigned_trip_returns_409 | API | 409 TRIP_INVALID_STATE |
| QA-55 | US-04 | Truck insurance expired since assignment | test_start_blocked_when_truck_document_expired_since_assignment | API | 422 TRIP_BLOCKED; one blocked-start event |
| QA-56 | US-04 | English driver gets English message | test_blocked_start_message_in_english_for_en_driver | API | Message in English |
| QA-57 | US-05 | Expired token | test_expired_token_returns_401 | API | 401 AUTH_REQUIRED |
| QA-58 | US-05 | Driver user on the staff login | test_driver_cannot_use_staff_login | API | 401 AUTH_INVALID_CREDENTIALS |
| QA-59 | US-05 | Company id in a request body is ignored | test_company_id_in_body_is_ignored | API | Record saved in the caller's company |
| QA-60 | US-05 | HR officer on a fleet route; fleet manager on an HR route | test_staff_roles_cannot_use_each_others_routes | API | 403 both ways |
| QA-61 | US-05 | Unknown sort field or page_size over 100 | test_list_with_bad_sort_or_page_size_returns_422 | API | 422 naming sort or page_size |
| QA-62 | US-05 | Letters of another company | test_letters_list_is_company_scoped | API | No foreign letters |
| QA-63 | US-06 | Licence fact with window_days | test_rule_licence_fact_with_window_returns_422 | API | 422 naming condition.window_days |
| QA-64 | US-06 | Unknown fact or operator | test_rule_with_unknown_fact_or_operator_returns_422 | API | 422 naming condition.fact or condition.op |
| QA-65 | US-06 | Cool-down out of range (0 or 366) | test_rule_cooldown_out_of_range_returns_422 | API | 422 naming cooldown_days |
| QA-66 | US-06 | Unbalanced braces | test_template_with_unbalanced_braces_returns_422 | API | 422 TEMPLATE_INVALID |
| QA-67 | US-06 | Activating a second rule by update | test_activate_second_rule_for_template_returns_409 | API | 409 RULE_CONFLICT |
| QA-68 | US-06 | A deactivated rule frees its template | test_new_rule_allowed_after_old_rule_deactivated | API | 201 |
| QA-69 | US-07 | Licence days counted in calendar days | test_licence_days_to_expiry_uses_calendar_days | Unit | Expiry today gives 0; expiry in 7 days gives 7 across a weekend |
| QA-70 | US-07 | Re-created rule does not reset cool-down | test_recreated_rule_does_not_reset_cool_down | API | Driver still skipped |
| QA-71 | US-07 | A failed letter still counts for cool-down | test_failed_letter_counts_for_cool_down | API | Driver skipped |
| QA-72 | US-07 | Two rules with different templates both send | test_rules_with_different_templates_both_queue_letters | API | Two letters for the driver |
| QA-73 | US-07 | Inactive rules are not run | test_run_ignores_inactive_rules | API | No letter from the inactive rule |
| QA-74 | US-07 | Running twice on the same day | test_second_run_same_day_queues_nothing | API | Second report all skipped; letter count unchanged |
| QA-75 | US-07 | Other company's drivers not evaluated | test_run_evaluates_only_callers_company | API | No letters for company B drivers |
| QA-76 | US-08 | Backoff after attempts 2, 3 and 4 | test_retry_backoff_is_5_15_60_minutes | API | Next attempt +5, +15, +60 minutes |
| QA-77 | US-08 | A letter not yet due is not sent | test_process_outbox_skips_letters_not_due | API | Status and attempts unchanged |
| QA-78 | US-08 | English driver's letter is in English | test_letter_rendered_in_english_for_en_driver | API | English subject and body |
| QA-79 | US-08 | Editing a template later does not change a queued letter | test_template_edit_does_not_change_queued_letter | API | Letter text unchanged |

## Business Rule Checkpoints (unit, no database or network)

| QA | Rule | Test | Pass condition |
|---|---|---|---|
| QA-80 | Document valid only before its expiry date (D-01) | test_document_invalid_on_expiry_date | Valid on D-1; invalid on D and D+1 |
| QA-81 | Dhaka date from UTC (NFR-02) | test_dhaka_date_from_utc_around_midnight | 17:59 UTC is the same Dhaka date; 18:00 UTC is the next |
| QA-82 | Working-day window start (D-08) | test_working_day_window_start_skips_friday_and_saturday | From Sunday 2026-12-20, 2 working days starts Thursday 2026-12-17 |
| QA-83 | Next date after cool-down (D-04, D-08) | test_cool_down_next_possible_date_in_working_days | Letter on 2026-12-14 with 30 working days gives 2027-01-25 |
| QA-84 | Template validation (D-07) | test_template_validation_finds_unknown_and_unbalanced_placeholders | Each problem listed with its field |
| QA-85 | Template rendering is text only (D-07) | test_render_does_not_execute_or_rescan_values | "{% import os %}" stays as text; a driver name containing "{{licence_number}}" is printed as given |
| QA-86 | Bangla digits in Bangla letters (SRS-TPL-04) | test_bangla_letter_dates_use_bangla_digits | 2026-12-14 renders as ২০২৬-১২-১৪ |
| QA-87 | Rule condition validation (D-02) | test_rule_condition_validation_per_fact | Window required for blocked_starts, forbidden for licence fact |
| QA-88 | Rule evaluation operators | test_rule_operators_compare_fact_and_value | Each of <, <=, >, >=, == gives the right result |
| QA-89 | Retry schedule (SRS-OUT-03) | test_backoff_schedule_and_max_attempts | 1, 5, 15, 60 minutes, then failed after 5 |
| QA-90 | Idempotency request hash | test_request_hash_differs_for_different_path_or_body | Same request gives the same hash; different path or body differs |
| QA-91 | Password hashing | test_password_hash_verifies_and_is_salted | Same password gives different hashes; both verify |

## Non-Functional Checkpoints

| QA | Requirement | Test | Level | Pass condition |
|---|---|---|---|---|
| QA-92 | NFR-11 No personal data in logs | test_logs_hold_no_personal_data_or_tokens | API | Captured logs after login, trip start and letter send contain no password, token, name, email, phone or letter text |
| QA-93 | FR-16 No stack trace | test_unexpected_error_returns_500_without_trace | API | 500 INTERNAL_ERROR; body has no traceback text |
| QA-94 | FR-33 OpenAPI file matches | test_committed_openapi_matches_app | API | docs/api/openapi.json equals app.openapi() |
| QA-95 | FR-30 Seed data usable | test_seed_creates_companies_users_and_sample_data | API | After migrations and seed: 3 companies, each role can log in, sample trips, templates and rules exist |
| QA-96 | SRS-DOC-01 OpenAPI examples exist | test_every_endpoint_has_openapi_examples | API | In app.openapi(), every operation with a request body has a request example, and every operation has at least one success and one error response example |
| QA-97 | NFR-10 Mobile routes versioned | test_driver_routes_are_under_mobile_v1 | API | Every route a driver token may call starts with /mobile/v1, and no /mobile/v1 route accepts a staff token |
| QA-98 | NFR-02 Timestamps stored in UTC | test_timestamps_stored_in_utc_and_returned_in_dhaka_time | API | A trip started with the clock at 2026-12-14 03:00 UTC stores started_at 03:00 UTC in the database and returns 2026-12-14T09:00:00+06:00 |

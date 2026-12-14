# User Stories - Acme Fleet and HR Letters

BMAD agent: Bob (Scrum Master)

| Field | Value |
|---|---|
| Project | Acme Logistics - Fleet and HR letters (project-3) |
| Stage | INCEPTION - User Stories |
| Date | 2026-12-14 |
| Inputs | requirements.md, srs.md, personas.md, epics.md, story-generation-plan.md |
| Format | ID and title; As a / I want / so that; at most 5 Given/When/Then scenarios; traceability. Remaining edge cases are in qa-checkpoints.md |

Each scenario names the test that will cover it. API tests live in tests/api, unit tests in tests/unit. Unless a scenario says otherwise, "today" is 2026-12-14 (Monday) in Dhaka, and the caller belongs to client company A.

## Definition of Done (applies to every story)

| ID | Item |
|---|---|
| DoD-01 | Every query is filtered by the caller's company (from the token); another company's record answers 404 NOT_FOUND |
| DoD-02 | Every route checks the caller's role on the server; a wrong role answers 403 FORBIDDEN |
| DoD-03 | Every error has the body {code, message, details}; 422 lists each bad field by name in details.fields; no stack trace ever |
| DoD-04 | List endpoints are paged (page, page_size default 20, max 100), sortable, and return {items, page, page_size, total} |
| DoD-05 | Every endpoint appears in Swagger (/docs) with a request and response example, including an error example, and in docs/api/openapi.json |
| DoD-06 | Logs hold no passwords, tokens, names, emails, phone numbers or letter text |
| DoD-07 | Times are stored in UTC and shown in Dhaka time (+06:00); date rules use the Dhaka date |
| DoD-08 | Bangla text is saved and returned unchanged (UTF-8) |
| DoD-09 | Each scenario below has a passing test with the named test function; ruff reports no errors |
| DoD-10 | Seed data (after the Alembic migrations) lets the story be tried at once |

## Story Summary

| Story | Epic | Persona | Title |
|---|---|---|---|
| US-01 | E1 | P-01 Fleet manager | Keep trucks and drivers with their document expiry dates |
| US-02 | E1 | P-01 Fleet manager | Assign or cancel a trip, blocked when a document is not valid on the planned date |
| US-03 | E2 | P-03 Driver | See my profile, document status and trips in one call |
| US-04 | E2 | P-03 Driver | Start and complete a trip safely on retry |
| US-05 | E3 | P-01, P-02, P-03 | Sign in and see only my own company's records |
| US-06 | E4 | P-02 HR officer | Write bilingual templates and rules that are checked on save and cannot clash |
| US-07 | E4 | P-02 HR officer | Dry-run a rule and run all rules, each letter once per cool-down |
| US-08 | E5 | P-02 HR officer | Deliver letters in the driver's language and retry when mail fails |

## US-01 Keep trucks and drivers with their document expiry dates

**As a** fleet manager, **I want** to record each truck's registration and insurance expiry and each driver's licence expiry, and find them by plate or name, **so that** the system can stop unsafe trips and I can see what runs out soon.

| # | Scenario | Given | When | Then | Test |
|---|---|---|---|---|---|
| 1 | Add a truck | I am a fleet manager of company A | I POST /api/v1/trucks with plate DHA-11-2233, registration expiry 2027-03-01 and insurance expiry 2027-02-01 | I get 201 with the truck, and it belongs to company A | test_create_truck_returns_201_in_callers_company |
| 2 | Duplicate plate | Truck DHA-11-2233 already exists in company A | I add another truck with plate DHA-11-2233 | I get 409 DUPLICATE naming plate_number | test_create_truck_with_existing_plate_returns_409 |
| 3 | Missing field named | - | I POST /api/v1/drivers without licence_expiry | I get 422 VALIDATION_ERROR and details.fields names licence_expiry | test_create_driver_without_licence_expiry_returns_422_naming_field |
| 4 | Search in Bangla | Driver "করিম উদ্দিন" exists in company A | I GET /api/v1/drivers?q=করিম | The items include that driver, with the name unchanged | test_search_drivers_by_bangla_name |
| 5 | HR officer reads but cannot write | I am an HR officer of company A | I GET /api/v1/drivers, then POST /api/v1/drivers | The list answers 200; the create answers 403 FORBIDDEN | test_hr_officer_can_list_but_not_create_drivers |

Traceability: FR-04, FR-05, FR-32; SRS-FLT-01, SRS-FLT-02, SRS-LST-03; brief item 01.

## US-02 Assign or cancel a trip, blocked when a document is not valid on the planned date

**As a** fleet manager, **I want** a trip assignment refused when the driver's licence or the truck's registration or insurance is not valid on the planned date, with every failing document listed, **so that** no unsafe trip is planned.

| # | Scenario | Given | When | Then | Test |
|---|---|---|---|---|---|
| 1 | Valid assignment | All three documents expire after 2026-12-20 | I POST /api/v1/trips with planned date 2026-12-20 | I get 201 and the trip status is assigned | test_assign_trip_with_valid_documents_returns_201 |
| 2 | Expiry day counts as expired | The truck's insurance expires on 2026-12-20 | I assign a trip planned for 2026-12-20 | I get 422 TRIP_BLOCKED with one failure: INSURANCE_EXPIRED, expiry date 2026-12-20; no trip is created | test_assign_blocked_when_insurance_expires_on_planned_date |
| 3 | Every failing document listed | The driver's licence expired 2026-12-01 and the truck's registration expires 2026-12-18 | I assign a trip planned for 2026-12-19 | I get 422 TRIP_BLOCKED listing LICENCE_EXPIRED and REGISTRATION_EXPIRED | test_assign_blocked_lists_every_failing_document |
| 4 | Planned date in the past | - | I assign a trip planned for 2026-12-13 | I get 422 PLANNED_DATE_IN_PAST naming planned_date | test_assign_trip_in_past_returns_422 |
| 5 | Cancel only an assigned trip | Trip 1 is assigned and trip 2 is started | I POST /api/v1/trips/1/cancel and /api/v1/trips/2/cancel | Trip 1 becomes cancelled; trip 2 answers 409 TRIP_INVALID_STATE | test_cancel_assigned_trip_and_refuse_started_trip |

Traceability: FR-06, FR-07, FR-10, FR-11; SRS-TRP-01, SRS-TRP-02, SRS-TRP-03; D-01, D-05; brief item 01.

## US-03 See my profile, document status and trips in one call

**As a** driver, **I want** one call that returns my profile, whether my licence and my trucks' papers are valid today, and my trips, **so that** the home screen loads fast on a weak signal.

| # | Scenario | Given | When | Then | Test |
|---|---|---|---|---|---|
| 1 | Home in one call | I have one assigned and one started trip | I GET /mobile/v1/me | I get my profile, my licence status, both trips with each truck's registration and insurance validity today, and server_date_dhaka | test_mobile_me_returns_profile_documents_and_trips |
| 2 | Licence expiring today shows as not valid | My licence expires on 2026-12-14 | I GET /mobile/v1/me | licence.valid_today is false and days_to_expiry is 0 | test_mobile_me_licence_expiring_today_is_not_valid |
| 3 | Dhaka date after midnight | The time is 2026-12-14 18:30 UTC (00:30 on 2026-12-15 in Dhaka) | I GET /mobile/v1/me | server_date_dhaka is 2026-12-15 | test_mobile_me_uses_dhaka_date_after_midnight |
| 4 | Only my own trips | Another driver in my company has trips | I GET /mobile/v1/me | None of that driver's trips are in my response | test_mobile_me_shows_only_own_trips |
| 5 | No token | - | I GET /mobile/v1/me without a token | I get 401 AUTH_REQUIRED | test_mobile_me_without_token_returns_401 |

Traceability: FR-13, FR-06; SRS-MOB-01; D-01; brief item 02.

## US-04 Start and complete a trip safely on retry

**As a** driver on a weak signal, **I want** to start and complete my trip with a key that makes retries safe, and to see any refusal in my language, **so that** a dropped signal never makes a second trip and I know what to do.

| # | Scenario | Given | When | Then | Test |
|---|---|---|---|---|---|
| 1 | Start a trip | My trip is assigned and all documents are valid today | I POST /mobile/v1/trips/7/start with Idempotency-Key K1 | I get 200 and the trip status is started | test_driver_starts_assigned_trip |
| 2 | Retry returns the first answer | The start with key K1 succeeded | I send the same request with K1 again | I get the same 200 body with header Idempotent-Replayed: true; the trip was started once | test_start_retry_with_same_key_replays_response |
| 3 | Blocked start in Bangla, counted once | My licence expires on 2026-12-14 and my language is bn | I start my trip with key K2, then retry with K2 | Both answers are the same 422 TRIP_BLOCKED with the message in Bangla; exactly one blocked start is recorded | test_blocked_start_message_in_bangla_and_counted_once |
| 4 | Same key, different request | I used key K1 to start trip 7 | I use K1 to complete trip 7 | I get 409 IDEMPOTENCY_KEY_REUSED and nothing changes | test_same_key_with_different_request_returns_409 |
| 5 | Complete a trip | Trip 7 is started | I POST /mobile/v1/trips/7/complete with key K3 | I get 200 and the trip status is completed | test_driver_completes_started_trip |

Traceability: FR-08, FR-09, FR-12, FR-14, FR-15, FR-16; SRS-TRP-03 to SRS-TRP-06, SRS-MOB-02 to SRS-MOB-04; D-01, D-06; brief items 01, 02.

## US-05 Sign in and see only my own company's records

**As a** fleet manager, HR officer or driver, **I want** to sign in and see only my own company's records (a driver only their own), **so that** no client company's data crosses to another.

| # | Scenario | Given | When | Then | Test |
|---|---|---|---|---|---|
| 1 | Staff sign in | User rafiq.a is a fleet manager of company A | I POST /api/v1/auth/login with the right password | I get 200 with a bearer token, role fleet_manager and company A's id | test_staff_login_returns_token_with_role_and_company |
| 2 | Wrong password | - | I log in with a wrong password | I get 401 AUTH_INVALID_CREDENTIALS, without saying which part was wrong | test_login_with_wrong_password_returns_401 |
| 3 | Another company's record | Truck 40 belongs to company B | A company A fleet manager GETs /api/v1/trucks/40 | I get 404 NOT_FOUND | test_other_company_truck_returns_404 |
| 4 | Lists show only my company, paged | Company A has 25 trucks and company B has 5 | A company A fleet manager GETs /api/v1/trucks?page=2&page_size=20 | I get 5 items and total 25, none from company B | test_truck_list_is_paged_and_company_scoped |
| 5 | Wrong role | I am a driver | I GET /api/v1/trucks with my token | I get 403 FORBIDDEN | test_driver_token_on_staff_route_returns_403 |

Traceability: FR-01, FR-02, FR-03, FR-31; SRS-AUTH-01 to SRS-AUTH-03, SRS-ISO-01 to SRS-ISO-03, SRS-LST-01; D-09; NFR-15; brief item 03.

## US-06 Write bilingual templates and rules that are checked on save and cannot clash

**As an** HR officer, **I want** templates in English and Bangla with safe placeholders, and rules stored as data that are checked when I save them, **so that** I can change letter rules without a release and nothing unsafe or conflicting is saved.

| # | Scenario | Given | When | Then | Test |
|---|---|---|---|---|---|
| 1 | Save a bilingual template | - | I POST /api/v1/hr/templates with key blocked-starts-warning, English and Bangla subjects and bodies using {{driver_name}} and {{fact_value}} | I get 201 with the template | test_create_bilingual_template_returns_201 |
| 2 | Unknown placeholder rejected | - | I save a template whose body_bn contains {{salary}} | I get 422 TEMPLATE_INVALID naming body_bn and salary; nothing is saved | test_template_with_unknown_placeholder_returns_422 |
| 3 | Bangla text required | - | I save a template without body_bn | I get 422 naming body_bn | test_template_without_bangla_body_returns_422 |
| 4 | Invalid rule named by field | - | I save a rule with fact blocked_starts and no window_days | I get 422 naming condition.window_days | test_rule_blocked_starts_without_window_returns_422 |
| 5 | Clashing rule refused | An active rule already uses template blocked-starts-warning | I save a second active rule for that template | I get 409 RULE_CONFLICT naming the existing rule | test_second_active_rule_for_same_template_returns_409 |

Traceability: FR-17 to FR-22; SRS-TPL-01 to SRS-TPL-03, SRS-RUL-01; D-02, D-03, D-07; brief items 04, 06.

## US-07 Dry-run a rule and run all rules, each letter once per cool-down

**As an** HR officer, **I want** to see what a rule would do before it sends anything, then run all rules so each driver gets each letter once per cool-down, **so that** letters are fair, on time and never doubled.

| # | Scenario | Given | When | Then | Test |
|---|---|---|---|---|---|
| 1 | Readable dry run, nothing sent | Rule "blocked_starts >= 3 in 10 working days" uses template blocked-starts-warning; driver Karim (bn) has 3 blocked starts this week | I POST /api/v1/hr/rules/{id}/dry-run | The report has a plain-words rule summary and an item for Karim: fact value 3, decision send, Bangla subject and body preview; no letter is stored | test_dry_run_reports_send_with_bangla_preview_and_stores_nothing |
| 2 | Run queues the letter | Same as scenario 1 | I POST /api/v1/hr/rules/run | One pending letter is queued for Karim in Bangla, and the report shows decision sent_to_outbox with its letter id | test_run_queues_one_letter_in_driver_language |
| 3 | Cool-down stops a second letter | Karim got the blocked-starts-warning letter on 2026-12-14; the rule's cool-down is 30 working days; today is 2026-12-20 | I run the rules | Karim is skipped with reason "cool-down: next letter possible on 2027-01-25"; no new letter | test_run_skips_driver_inside_cool_down |
| 4 | Window counts working days | Today is Sunday 2026-12-20; the window is 2 working days; Karim had blocked starts on Wed 2026-12-16, Thu 2026-12-17 and Sat 2026-12-19 | I dry-run the rule | Karim's fact value is 2 (Thursday and Saturday count; Wednesday is outside) | test_blocked_starts_window_counts_working_days |
| 5 | Dry run of an unsaved rule | - | I POST /api/v1/hr/rules/dry-run with a rule body | I get the report; no rule and no letter is saved | test_dry_run_of_unsaved_rule_saves_nothing |

Traceability: FR-23, FR-24, FR-25; SRS-RUL-02 to SRS-RUL-06; D-04, D-08; brief items 04, 05.

## US-08 Deliver letters in the driver's language and retry when mail fails

**As an** HR officer, **I want** queued letters sent in each driver's language, retried when mail fails, and the final failures shown to me, **so that** every driver gets the letter and none is lost silently.

| # | Scenario | Given | When | Then | Test |
|---|---|---|---|---|---|
| 1 | Letter sent | A pending Bangla letter for Karim is due | I POST /api/v1/hr/outbox/process | The letter is sent; a UTF-8 .eml file holds the Bangla subject and body unchanged | test_process_outbox_sends_bangla_letter_as_utf8_eml |
| 2 | Failed send is retried later | The mail sender fails | I process the outbox | The letter stays pending with attempts 1, next attempt 1 minute later, and last_error set | test_failed_send_schedules_retry_after_one_minute |
| 3 | Fifth failure marks it failed | The letter has failed 4 times and the sender fails again | I process the outbox when it is due | The letter status becomes failed with attempts 5 | test_fifth_failed_send_marks_letter_failed |
| 4 | HR sees failed letters | Two letters are failed and three are sent | I GET /api/v1/hr/letters?status=failed | I get the two failed letters with their last error | test_list_failed_letters_filtered_by_status |
| 5 | HR retries a failed letter | A letter is failed | I POST /api/v1/hr/letters/{id}/retry, then process the outbox with a working sender | The letter goes back to pending with attempts 0, then is sent | test_retry_failed_letter_sends_it |

Traceability: FR-25 to FR-28; SRS-OUT-01 to SRS-OUT-05; D-04; brief item 04.

## Persona to Story Map

| Persona | US-01 | US-02 | US-03 | US-04 | US-05 | US-06 | US-07 | US-08 |
|---|---|---|---|---|---|---|---|---|
| P-01 Fleet manager | Primary | Primary | - | - | Yes | - | - | - |
| P-02 HR officer | Reads | - | - | - | Yes | Primary | Primary | Primary |
| P-03 Driver | - | Affected | Primary | Primary | Yes | - | Affected | Receives |

## Requirement Coverage

| Requirement | Covered by |
|---|---|
| FR-01 Login | US-05 |
| FR-02, FR-03 Isolation | US-05, DoD-01 |
| FR-04, FR-05 Trucks and drivers | US-01 |
| FR-06 Document validity | US-02, US-03 |
| FR-07 Assignment check | US-02 |
| FR-08, FR-09 Start check and blocked-start record | US-04 |
| FR-10, FR-11 Assign, list, cancel | US-02 |
| FR-12 Start and complete | US-04 |
| FR-13 Mobile home | US-03 |
| FR-14, FR-15 Idempotency | US-04 |
| FR-16 Error format | US-04, DoD-03 |
| FR-17 to FR-22 Templates and rules | US-06 |
| FR-23 to FR-25 Run, dry run, letters | US-07 |
| FR-26 to FR-28 Outbox and mail | US-08 |
| FR-29 Swagger | DoD-05 |
| FR-30 Migrations and seed | DoD-10 |
| FR-31 Paging | US-05, DoD-04 |
| FR-32 Search | US-01 |
| FR-33 OpenAPI file | DoD-05 |

## INVEST Check

| Story | Independent | Negotiable | Valuable | Estimable | Small | Testable | Note |
|---|---|---|---|---|---|---|---|
| US-01 | Yes | Yes | Yes | Yes | Yes | Yes | Base data for US-02 |
| US-02 | Yes (uses seeded trucks and drivers) | Yes | Yes | Yes | Yes | Yes | - |
| US-03 | Yes | Yes | Yes | Yes | Yes | Yes | - |
| US-04 | Yes (uses seeded trips) | Yes | Yes | Yes | Yes | Yes | Largest story; edge cases moved to QA checkpoints |
| US-05 | Yes | Yes | Yes | Yes | Yes | Yes | Cross-cutting rules also in DoD |
| US-06 | Yes | Yes | Yes | Yes | Yes | Yes | - |
| US-07 | Yes (uses seeded templates, rules and blocked starts) | Yes | Yes | Yes | Yes | Yes | - |
| US-08 | Yes (uses seeded letters) | Yes | Yes | Yes | Yes | Yes | - |

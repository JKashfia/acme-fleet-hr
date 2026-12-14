# Requirements Verification Questions

Project: Acme Logistics - Fleet and HR letters (project-3)
Stage: INCEPTION - Requirements Analysis (Standard depth)

Please answer each question by putting a letter after its `[Answer]:` tag. If no option fits, choose the last option (Other) and describe what you want after the tag. Options marked **(recommended)** are my suggestion for a 4-hour scope; you are free to choose differently.

Already fixed by you or the brief, so not asked here: Python 3.13, FastAPI, SQLite, no Docker, no frontend, mobile API under `/mobile/v1`, Dhaka time (Asia/Dhaka, UTC+6), English and Bangla letters, no GPS/fuel/maintenance/bulk downloads.

---

## Section A - Inputs and access

## Question 1
The brief ends with a link to a "detailed spec" (`file:///Users/bs01616/app/.../read.html?doc=modules-hr-projects-project-3-brief`). It is a local file on another machine and I cannot open it. How should I proceed?

A) Proceed with the brief only; record my interpretations as assumptions in the SRS **(recommended)**

B) I will paste or save the detailed spec into `docs-input/` before you continue

C) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 2
How should API callers authenticate and be identified (role and client company)?

A) Static API key per user, sent as an `X-API-Key` header; each key maps to one user with one role and one client company; keys are seeded **(recommended)**

B) Username and password login that returns a JWT bearer token carrying role and company

C) No real authentication: trust `X-Company-Id` and `X-Role` headers (demo only)

D) Other (please describe after [Answer]: tag below)

[Answer]: B

## Question 3
Is there any user who can see more than one client company?

A) No. Every user (fleet manager, HR officer, driver) belongs to exactly one client company and sees only that company's data; companies, users and keys are created by a seed script **(recommended)**

B) Yes, an Acme-wide admin role can create companies and users, but cannot read any company's trucks, drivers, trips or letters

C) Yes, an Acme-wide admin role can read everything across companies

D) Other (please describe after [Answer]: tag below)

[Answer]: A

---

## Section B - Safe trips (brief items 01 and 03)

## Question 4
What does "expires today" mean? (The brief asks you to decide; the choice and reason go in the SRS.) A licence, registration or insurance has expiry date D.

A) The document is already invalid on day D: blocked from 00:00 Dhaka time on D. Reason: safety first, and a trip started on D could run past midnight on an expired document **(recommended)**

B) The document is valid through the end of day D: blocked from 00:00 Dhaka time on D+1

C) Valid through D, but a trip is blocked if its planned end date (Dhaka) is after D

D) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 5
What trip lifecycle is in scope?

A) Fleet manager assigns a truck and driver to a trip (status `assigned`); driver starts it (`started`) and completes it (`completed`) from the mobile API; manager can cancel an assigned trip **(recommended)**

B) As A, plus drivers can report stops/events during the trip

C) Only assign and start; no completion or cancel

D) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 6
How should the mobile API make sure a retry never creates or starts a trip twice?

A) The phone sends an `Idempotency-Key` header (a UUID it generates once per action); the server stores the key with the response, scoped to the driver, and a retry with the same key returns the original response without doing the work again; same key with a different body returns 409 **(recommended)**

B) The phone generates the trip's own UUID and uses `PUT /trips/{uuid}`; repeating the PUT is harmless

C) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 7
"One call per screen" for the driver app. Which screens should the mobile API serve?

A) Three: Home (`GET /mobile/v1/me` - profile, document expiry status, today's and upcoming trips in one response), Start trip, Complete trip **(recommended)**

B) As A, plus a "My letters" screen listing warning letters sent to the driver

C) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 8
"Errors a phone can show as they are." What should an error body look like?

A) `{"code": "LICENCE_EXPIRED", "message": "<text in the driver's language>", "details": {...}}`; mobile API messages use the driver's language (English or Bangla); the back-office API uses English **(recommended)**

B) Same shape but English only everywhere

C) Return both languages in every error: `message_en` and `message_bn`

D) Other (please describe after [Answer]: tag below)

[Answer]: A

---

## Section C - HR letter rules (brief items 04, 05 and 06)

## Question 9
What conditions should an HR rule be able to check in this first version?

A) A small fixed set of driver facts: days until licence expiry, number of blocked trip-start attempts in the last N days, number of trips completed late in the last N days. HR combines them with a comparison and threshold **(recommended)**

B) Only licence expiry (warn N days before, and when expired)

C) Fleet managers record named incidents (e.g. "late", "damage"), and rules count incidents of a type in the last N days

D) Other (please describe after [Answer]: tag below)

[Answer]: D) Two facts only: days until licence expiry, and number of blocked trip-start attempts in the last N days. No late-trips fact.
## Question 10
How is a rule written and validated? (The brief asks you to decide.)

A) As structured JSON validated against a schema: `{"fact": "blocked_starts", "op": ">=", "value": 3, "window_days": 30}`, plus template, cool-down and active flag. Unknown facts, operators or bad values are rejected on save with a clear error. No expression language **(recommended)**

B) As a small text expression, e.g. `blocked_starts(30d) >= 3`, parsed by a safe custom parser

C) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 11
How are rules kept from clashing with each other? (The brief asks you to decide.)

A) Each rule is tied to one letter template. Only one active rule per company may use a given template; saving a second active rule for the same template is rejected with 409. Different templates may both fire for the same driver **(recommended)**

B) Rules have a priority; when several match the same driver in one run, only the highest-priority letter is sent

C) No save-time check; the cool-down alone prevents duplicate letters

D) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 12
How long is the cool-down, and what counts as "the same letter"? (The brief asks you to decide.)

A) Cool-down is set per rule (default 30 days, allowed 1 to 365). "Same letter" means same company + same driver + same template. A letter is not sent again within the cool-down even if the rule is edited or re-created **(recommended)**

B) Fixed 30 days for every rule; "same letter" means same driver + same rule

C) Fixed 7 days; "same letter" means same driver + same template

D) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 13
When are rules evaluated?

A) On demand: HR calls `POST /hr/rules/run` (real) or `POST /hr/rules/{id}/dry-run` (sends nothing). An external scheduler (e.g. Windows Task Scheduler or cron) can call the run endpoint daily; no scheduler inside the app **(recommended)**

B) As A, plus an in-process background job that runs every day at a set Dhaka time

C) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 14
How are letters "mailed", and how are failures retried?

A) Letters go into an outbox table. A pluggable mail sender delivers them; the default is a fake sender that writes `.eml` files to a folder and can be told to fail for testing. Failed sends are retried with backoff (e.g. 1, 5, 15, 60 min) up to 5 attempts, then marked `failed` for HR to see. Retries are processed by `POST /hr/outbox/process` **(recommended)**

B) Real SMTP (settings from environment variables) with the same outbox and retry logic

C) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 15
What template syntax should letters use? (Brief: templates are text and never run as code.)

A) Plain text with `{{placeholder}}` fields from a fixed allow-list (e.g. `driver_name`, `licence_expiry`, `company_name`, `fact_value`); filled by simple string replacement, no logic, no loops; unknown placeholders are rejected when the template is saved **(recommended)**

B) A sandboxed template engine (e.g. Jinja2 sandbox) with conditionals

C) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 16
Must every template have both an English and a Bangla version?

A) Yes. A template is rejected on save unless it has both `body_en` and `body_bn` (and subjects); each letter is sent in the driver's preferred language **(recommended)**

B) No. Bangla is optional; if missing, the driver gets the English version

C) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 17
What should a dry run return so HR can "read and act on" it?

A) A JSON report: rule summary in plain words, then per matching driver: name, language, the fact value that matched, whether a letter would be sent or skipped (and why, e.g. "cool-down until 2027-01-05"), and the full rendered letter preview. Plus totals. Nothing is saved or sent **(recommended)**

B) Only counts: how many drivers match and how many would be sent

C) Other (please describe after [Answer]: tag below)

[Answer]: A

---

## Section D - AI-DLC extensions

## Question 18: Security Extensions
Should security extension rules be enforced for this project?

A) Yes — enforce all SECURITY rules as blocking constraints (recommended for production-grade applications)

B) No — skip all SECURITY rules (suitable for PoCs, prototypes, and experimental projects)

X) Other (please describe after [Answer]: tag below)

Note: client-company isolation, authentication and safe templates are brief requirements and will be built either way. This question only controls the extra baseline rule set.

[Answer]: B.

## Question 19: Resiliency Extensions
Should the resiliency baseline be applied to this project?

**What this extension is.** Enabling it applies a set of **directional, design-time best practices** for building resilient systems, derived from the **AWS Well-Architected Framework (Reliability Pillar)** and resilience-review guidance. It steers requirements, design, and code toward fault tolerance, high availability, observability, and recoverability — covering 15 practice areas across business goals, change management, observability, high availability, disaster recovery, and continuous improvement.

**What this extension is NOT.** Enabling it does **not** make your workload production-ready, nor does it certify or guarantee any availability, RTO, or RPO target. It is a **starting point** that scaffolds good resiliency decisions early — it is not a substitute for a formal **AWS Well-Architected Review** of the built system.

Treat the output as a well-grounded **first draft of your resiliency posture** to build on and validate — not a finished, production-certified result.

A) Yes — apply the resiliency baseline as directional best practices and design-time guidance (recommended for business-critical workloads, as an informed starting point that you can validate and harden before go-live)

B) No — skip the resiliency baseline (suitable for PoCs, prototypes, and experimental projects where rapid iteration matters more than reliability)

X) Other (please describe after [Answer]: tag below)

Note: idempotent trips and mail retries are brief requirements and will be built either way.

[Answer]: B.

## Question 20: Property-Based Testing Extension
Should property-based testing (PBT) rules be enforced for this project?

A) Yes — enforce all PBT rules as blocking constraints (recommended for projects with business logic, data transformations, serialization, or stateful components)

B) Partial — enforce PBT rules only for pure functions and serialization round-trips (suitable for projects with limited algorithmic complexity)

C) No — skip all PBT rules (suitable for simple CRUD applications, UI-only projects, or thin integration layers with no significant business logic)

X) Other (please describe after [Answer]: tag below)

[Answer]: C.
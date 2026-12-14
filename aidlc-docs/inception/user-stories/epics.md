# Epics - Acme Fleet and HR Letters

BMAD agent: John (Product Manager)

| Field | Value |
|---|---|
| Project | Acme Logistics - Fleet and HR letters (project-3) |
| Stage | INCEPTION - User Stories |
| Date | 2026-12-14 |
| Inputs | brd.md, prd.md, srs.md, personas.md, story-generation-plan.md |

One epic per goal of the operations director. Stories are written in stories.md, and the QA checkpoints for each story are in qa-checkpoints.md.

## Epic Summary

| Epic | Goal | Brief item | Business objective | Stories |
|---|---|---|---|---|
| E1 Safe trips | No trip is assigned or started with an expired licence, registration or insurance | 01 | BO-01 | US-01, US-02 |
| E2 Reliable mobile trips | Drivers start and complete trips reliably on a bad network; a retry never makes a second trip | 02 | BO-02 | US-03, US-04 |
| E3 Company isolation and access | Every record belongs to one client company and no company sees another's; each role does only its own actions | 03 | BO-05 | US-05 |
| E4 HR letter rules | HR rules saved as data, checked on save, dry-run before use, sending each letter once per cool-down | 04, 05, 06 | BO-03, BO-04 | US-06, US-07 |
| E5 Letter delivery | Letters reach drivers in their language and are retried when mail fails | 04 | BO-03 | US-08 |

## E1 Safe trips

| Aspect | Detail |
|---|---|
| Problem | A truck left with an expired licence and insurance; police stopped it; a client threatened to leave (BP-01) |
| Outcome | Fleet managers keep expiry dates in the system; assignment checks them against the planned date and start checks them against today, in Dhaka time |
| Business rules | BR-01 (expiry day counts as expired), BR-02 (assignment vs start date) |
| SRS decisions | D-01, D-05 |
| Personas | P-01 primary; P-03 affected |
| Stories | US-01 Trucks and drivers with expiry dates; US-02 Assign or cancel a trip, blocked when a document is not valid |
| Success measure | M-01: zero trips assigned or started with an expired document |

## E2 Reliable mobile trips

| Aspect | Detail |
|---|---|
| Problem | The drivers' app logged two trips when the signal dropped (BP-02) |
| Outcome | One call per screen; start and complete carry an Idempotency-Key, so a retry returns the first answer; refusals are shown in the driver's language |
| Business rules | BR-01, BR-02 |
| SRS decisions | D-06 |
| Personas | P-03 primary |
| Stories | US-03 Home in one call; US-04 Start and complete safely on retry |
| Success measure | M-02: zero duplicate trips or starts from retries; M-06: one call per screen |

## E3 Company isolation and access

| Aspect | Detail |
|---|---|
| Problem | Three client companies' data must never mix (BP-06) |
| Outcome | Sign-in gives a token with role and company; every query is filtered by company; another company's or another driver's record answers 404; a wrong role answers 403; lists are paged |
| Business rules | BR-03, BR-10 |
| SRS decisions | D-09 |
| Personas | P-01, P-02, P-03 |
| Stories | US-05 Sign in and see only your own company's records |
| Success measure | M-03: zero cross-company records from any endpoint |

## E4 HR letter rules

| Aspect | Detail |
|---|---|
| Problem | Letters were late, doubled and English only; rule changes needed a release (BP-03, BP-04, BP-05) |
| Outcome | Bilingual templates with safe placeholders; rules as validated JSON, one active rule per template; a readable dry run; a run that sends each letter once per cool-down counted in working days |
| Business rules | BR-04, BR-05, BR-06, BR-07, BR-09 |
| SRS decisions | D-02, D-03, D-04, D-07, D-08 |
| Personas | P-02 primary; P-03 affected |
| Stories | US-06 Templates and rules checked on save; US-07 Dry run and run with cool-down |
| Success measure | M-04: zero letters sent twice inside a cool-down; SC-06: rule created, dry-run, run and deactivated with no code change |

## E5 Letter delivery

| Aspect | Detail |
|---|---|
| Problem | Letters did not arrive reliably and some drivers could not read them (BP-03, BP-04) |
| Outcome | Letters are queued in an outbox in the driver's language, sent through a mail sender, retried with backoff, and shown to HR when they finally fail |
| Business rules | BR-05, BR-08 |
| SRS decisions | D-04 (a failed letter still counts for the cool-down) |
| Personas | P-02 primary; P-03 affected |
| Stories | US-08 Letters delivered in the driver's language and retried |
| Success measure | M-05: zero letters in the wrong language; SC-05: Bangla correct in API and .eml files |

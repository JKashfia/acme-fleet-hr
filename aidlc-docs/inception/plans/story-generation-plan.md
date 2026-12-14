# Story Generation Plan

Stage: INCEPTION - User Stories (Part 1 - Planning)
Inputs: requirements.md, brd.md, prd.md, srs.md (amended 2026-12-14), user-stories-assessment.md
Outputs (Markdown in aidlc-docs/inception/user-stories/, Excel copy of each at the top of aidlc-docs/): personas.md, epics.md, stories.md, qa-checkpoints.md

## Authorship (BMAD)

| Artifact | BMAD agent |
|---|---|
| personas.md | Sally (UX Designer) |
| epics.md | John (Product Manager) |
| stories.md (stories and Given/When/Then criteria) | Bob (Scrum Master) |
| qa-checkpoints.md | Quinn (QA Engineer) |

## Decisions From the Answers

| Q | Decision |
|---|---|
| Q1 | Epic-based: 5 epics, one per brief goal |
| Q2 | Three personas: fleet manager, HR officer, driver |
| Q3 | Coarse: 6 to 8 stories in total (8 planned, see outline) |
| Q4 | ID and title; As a / I want / so that; Given/When/Then; traceability line |
| Q5 + clarification | Happy path plus the most important edge cases, at most 5 scenarios per story; every remaining SRS edge case becomes a test case in qa-checkpoints.md |
| Q6 | Dedicated isolation-and-access epic, plus a shared Definition of Done in stories.md |
| Course rules | Paging, Bangla search, 422 naming fields, wrong role 403, working-day cool-down and window appear in the stories or the Definition of Done; each Given/When/Then and each QA checkpoint names the test that will cover it |

## Breakdown Approaches Considered

| Approach | Benefit | Trade-off |
|---|---|---|
| User journey-based | Reads like the PRD journeys J-01 to J-03 | Cross-cutting needs (isolation, errors) get scattered |
| Feature-based | Maps one to one to API areas | Loses the user's point of view |
| Persona-based | Clear ownership per user type | HR and fleet stories share rules (expiry), causing duplication |
| Domain-based | Matches future code modules | Too technical for business review |
| Epic-based | Epics per brief goal, stories per user capability; easy to trace to the six brief items | Needs a clear rule for cross-cutting stories |

## Execution Checklist

- [x] 1. Generate personas.md (Sally): three personas with goals, frustrations, context (device, network, language) and what the API must do for them
- [x] 2. Generate epics.md (John): five epics with goal, brief item, business rules and the stories in each
- [x] 3. Write stories.md (Bob): the 8 stories in the agreed format
- [x] 4. Write at most 5 Given/When/Then scenarios per story: happy path first, then the most important edge cases
- [x] 5. Write the shared Definition of Done in stories.md (company filter, role check, error body, 422 naming fields, paging, Swagger example, no personal data in logs)
- [x] 6. Trace every story to FR and SRS IDs; check every FR-01 to FR-33 is covered by a story or the Definition of Done
- [x] 7. Map personas to stories (table in stories.md)
- [x] 8. Check every story against INVEST (Independent, Negotiable, Valuable, Estimable, Small, Testable) and fix any that fail
- [x] 9. Generate qa-checkpoints.md (Quinn): one checkpoint per Given/When/Then scenario plus every remaining SRS edge case, each with the test name that will cover it, its level (unit or API) and pass condition
- [x] 10. Add the "BMAD agent:" line naming the agent to each file; check no angle-bracket template text remains
- [x] 11. Export the Excel copy of each file to the top of aidlc-docs/ (tools/md_to_xlsx.py --out-dir aidlc-docs)

## Draft Story Outline (from answers Q1 A, Q3 Other: 6 to 8 coarse stories)

Proposed for approval with the plan. Final wording, scenarios and traceability are written in Part 2.

| Epic (John) | Story (Bob) | Persona | Main FR |
|---|---|---|---|
| E1 Safe trips | US-01 Fleet manager keeps trucks and drivers with their document expiry dates | Fleet manager | FR-04, FR-05, FR-06 |
| E1 Safe trips | US-02 Fleet manager assigns or cancels a trip, blocked when a document is not valid on the planned date | Fleet manager | FR-07, FR-10, FR-11 |
| E2 Reliable mobile trips | US-03 Driver sees profile, document status and trips in one call | Driver | FR-13 |
| E2 Reliable mobile trips | US-04 Driver starts and completes a trip safely on retry; a blocked start is refused in their language and recorded once | Driver | FR-08, FR-09, FR-12, FR-14, FR-15, FR-16 |
| E3 Company isolation and access | US-05 Staff and drivers sign in and see only their own company's records, paged and searchable in Bangla or English | All | FR-01, FR-02, FR-03 |
| E4 HR letter rules | US-06 HR officer writes bilingual templates and rules that are checked on save and cannot clash | HR officer | FR-17 to FR-22 |
| E4 HR letter rules | US-07 HR officer dry-runs a rule and runs all rules, each letter once per cool-down | HR officer | FR-23, FR-24, FR-25 |
| E5 Letter delivery | US-08 Letters reach drivers in their language and are retried when mail fails | HR officer, Driver | FR-26, FR-27, FR-28 |

FR-29 (Swagger examples), FR-30 (migrations and seed), FR-31 (paging) and FR-33 (OpenAPI file) go in the shared Definition of Done (Q6 A). FR-32 (Bangla search) is in US-01 and US-05. Working-day cool-down and window (D-08) are in US-07; a manager's team is the whole company (D-09) in US-05.

## Questions

Please put a letter after each `[Answer]:` tag. If no option fits, choose the last option (Other) and describe what you want. Options marked **(recommended)** are my suggestion for a 4-hour scope.

## Question 1
How should the stories be organised?

A) Epic-based: one epic per brief goal (Safe trips, Reliable mobile trips, Company isolation and access, HR letter rules, Letter delivery), each with user stories from the persona's point of view **(recommended)**

B) User journey-based: one section per PRD journey (assign trip, driver trip on weak signal, HR rule set-up)

C) Persona-based: one section per persona

D) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 2
Which personas should be written?

A) Three user personas: fleet manager, HR officer, driver (Bangla reader on a cheap phone with a poor signal) **(recommended)**

B) As A, plus the Operations Director as a non-user stakeholder persona

C) Four user personas: as A, but two drivers (one Bangla reader, one English reader), to keep both languages in view

D) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 3
How big should each story be?

A) One story per user capability, roughly one to two endpoints each, about 18 to 22 stories in total **(recommended)**

B) Coarse: one story per PRD feature F-01 to F-15, about 15 stories

C) Fine: one story per endpoint and per error case, 35 or more stories

D) Other (please describe after [Answer]: tag below)

[Answer]: D) Coarse: 6 to 8 stories in total, one per main capability (at least 5 are required by the assignment). Keep it small enough to build and test in the time left.

## Question 4
What format should each story use?

A) ID and title; "As a (persona), I want (capability), so that (benefit)"; Given/When/Then scenarios; traceability line (FR, SRS and brief item IDs) **(recommended)**

B) As A, plus a size estimate (S, M, L) per story

C) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 5
How many Given/When/Then scenarios per story?

A) One happy path plus every edge case named in the SRS for that story (e.g. expiry day itself, replay with same key, same key with different body, other company's id, cool-down not yet over); typically 3 to 5 scenarios **(recommended)**

B) One happy path and one main error scenario per story

C) Exhaustive: every validation rule and error code as its own scenario

D) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 6
How should company isolation and the error format be covered, given they apply to every endpoint?

A) A dedicated isolation-and-access epic with its own stories, plus a short shared "Definition of Done" in stories.md that every story must meet (company filter, error body shape, Swagger example). Stories do not repeat it **(recommended)**

B) Add an isolation scenario and an error-format scenario to every story

C) Other (please describe after [Answer]: tag below)

[Answer]: A

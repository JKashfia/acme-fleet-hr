# Requirement Change Questions - HR Module Common Instructions

Source: `C:\Users\BS01449\Downloads\hr-module-common-instructions.md` (HR module instructions for every project), adopted by the user on 2026-12-14.

These instructions apply on top of the approved requirements. I will amend the existing documents (requirements, BRD, PRD, SRS, story plan) rather than restart the stage. Most items have one clear reading and are listed under "Changes I will make". The questions below cover the points that need your decision.

Please put a letter after each `[Answer]:` tag. If no option fits, choose the last option (Other) and describe what you want.

## Changes I will make (no decision needed)

| # | Instruction | Change |
|---|---|---|
| C-01 | Plan before code 2: BRD, PRD, SRS, personas, epics, user stories and QA checkpoints in .md and Excel | Every one of these gets an Excel copy (answers my earlier open question: yes, future documents too) |
| C-02 | Plan before code 1: documents in order requirements, BRD, PRD, SRS, personas, epics, user stories, QA checkpoints | Add a QA checkpoints document written by BMAD agent Quinn (QA Engineer), after the stories |
| C-03 | Plan before code 4: architecture diagram and ERD as Mermaid in inception/application-design/ | Application Design stage will run and produce both Mermaid diagrams; no code before plan and design are approved |
| C-04 | Build 1: committed OpenAPI file at most four folders deep | Export `docs/api/openapi.json` from FastAPI and keep it matching every endpoint (a test will compare them) |
| C-05 | Build 2: database choice and reason in the SRS | Add the reason for SQLite to the SRS |
| C-06 | Build 3: schema by migrations, invented seed data loaded so the app can be tried at once | Schema created by migrations (see Question 4); seed loads companies, users, trucks, drivers, trips, templates and rules |
| C-07 | Build 4: start with one command, the stack's usual commands written in the README | README gives install, migrate + seed, run commands; a Makefile wraps them |
| C-08 | Build 5: commit .env.example with every setting; never commit .env or secrets | Add .env.example (DATABASE_URL, JWT_SECRET, JWT_EXPIRES_MINUTES, MAIL_OUTPUT_DIR, MAIL_FAIL_MODE, LOG_LEVEL); real values only in .env (already git-ignored) |
| C-09 | Build 6: hashed passwords, each role only its own actions, every route checked on the server | Already in the SRS; a test per protected route checks the wrong role gets 403 |
| C-10 | Build 7: 422 naming the bad fields, 401, 403, 404, 409; never a crash or stack trace | Validation errors list each bad field in details; a catch-all handler returns 500 INTERNAL_ERROR without a trace |
| C-11 | Build 8: lists that can grow are paged and can be sorted or filtered | All list endpoints get `page`, `page_size` (default 20, max 100), `sort`, and filters (trips: status, driver_id, date range; letters: status, driver_id; drivers: search) |
| C-12 | Build 9: times stored in UTC, shown in Dhaka time | Already in the SRS (NFR-02) |
| C-13 | Build 10: logs never hold passwords, tokens or personal data | Logging records ids, codes and timings only; no names, emails, phones, bodies or tokens |
| C-14 | Build 11: .gitignore covers .env and every AI tool folder | Current .gitignore covers .env, .claude/, .venv/ and _bmad-output/; I will add the other common AI tool folders. No Dockerfile, so no .dockerignore |
| C-15 | Every HR project 2: Dhaka time | Already in the SRS |
| C-16 | Every HR project 4: names, letters and searches in Bangla and English, from saving to printing | Add name search (drivers, trucks by plate) that works with Bangla text; tests with Bangla names |
| C-17 | Test 1-3, 5-8: tests named after each acceptance criterion; unit tests away from DB and network; API tests good and bad per endpoint; one command; coverage; linter clean | tests/unit and tests/api folders; pytest with coverage; ruff as linter; `make test` runs everything |
| C-18 | Code and Git 8: no documents beyond the ones the paper lists | No extra notes or summaries; only AI-DLC's required working files, the listed business documents, README.md and SUBMISSION.md |
| C-19 | Code and Git 1-2, 5: no AI co-author; typed commit messages; never commit AI tool folders | You commit yourself (unchanged). I will suggest typed messages (feat, fix, docs, test, chore) when a step is ready |

## Question 1
"Count working days only: Friday and Saturday are the weekend." Where should working days apply in this project? (Document expiry dates are legal calendar dates and stay calendar dates either way.)

A) All day counts in HR rules use working days (Sunday to Thursday): the cool-down, the blocked-start window, and "days until licence expiry". For example, a 10-working-day cool-down started on a Thursday ends two weeks later, not 10 calendar days later **(recommended)**

B) Only the cool-down and the blocked-start window use working days; "days until licence expiry" stays in calendar days, because it counts down to a calendar date

C) Nothing in this project counts days that way; record in the SRS why working days do not apply

D) Other (please describe after [Answer]: tag below)

[Answer]: B

## Question 2
Where should the Excel copies live? The instructions' example shows `aidlc-docs/inception/requirements/brd.md` with `aidlc-docs/brd.xlsx` (at the top of aidlc-docs/), while you asked for copies beside the .md files.

A) At the top of aidlc-docs/ as in the example (aidlc-docs/brd.xlsx, aidlc-docs/prd.xlsx, ...); move the existing copies there **(recommended, matches what the checker is shown to read)**

B) Beside each .md, as now

C) Both places

D) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 3
The instructions say "the starter already has each .md file in its place; fill them in and keep their names and folders, because the checker reads them there", and they mention SUBMISSION.md and Makefile.example from the starter. This repo has none of these: no aidlc-docs/ placeholders, no SUBMISSION.md, no Makefile.example. How should I proceed?

A) You will add the starter's files (aidlc-docs placeholders, SUBMISSION.md, Makefile.example, README if any) to this repo; I then move my content into the starter's file names and folders **(recommended, so the checker finds them)**

B) There is no other starter; keep the AI-DLC standard paths (inception/requirements/, inception/user-stories/, inception/application-design/) and I create SUBMISSION.md and a Makefile from the sample in the instructions

C) Other (please describe after [Answer]: tag below)

[Answer]: B) There is no starter. Use the AI-DLC standard paths and create SUBMISSION.md and a Makefile (with install and test targets) from the sample in the instructions.

## Question 4
"Create the database schema with migrations." Which migration tool?

A) Alembic (the standard migration tool for SQLAlchemy), with one initial migration and later ones as the schema changes; `alembic upgrade head` then the seed command **(recommended)**

B) Numbered plain SQL files applied in order by a small script that records which ones ran

C) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 5
"Each user sees only their own records, and a manager only their team's. Anyone else's answers 404." What is a fleet manager's or HR officer's "team" here?

A) All drivers, trucks, trips and letters of their own client company; drivers see only their own record, trips and letters (as already in the SRS) **(recommended)**

B) Each driver is assigned to one fleet manager; a fleet manager sees only their own drivers and those drivers' trips; HR officers see the whole company

C) Other (please describe after [Answer]: tag below)

[Answer]: A

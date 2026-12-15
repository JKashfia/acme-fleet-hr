# Application Design Plan

Stage: INCEPTION - Application Design
Inputs: requirements.md, srs.md, stories.md, qa-checkpoints.md, execution-plan.md
Outputs (aidlc-docs/inception/application-design/): components.md, component-methods.md, services.md, component-dependency.md, application-design.md (consolidated, holding the Mermaid architecture diagram and the Mermaid ERD)

## Execution Checklist

- [x] 1. Identify components and their responsibilities from FR-01 to FR-33 and the 8 stories (components.md)
- [x] 2. Define method signatures with input and output types for each component; business rules stay as referenced in the SRS (component-methods.md)
- [x] 3. Define the service layer and how each request is orchestrated: assign trip, start trip with idempotency, rule run, dry run, outbox processing (services.md)
- [x] 4. Write the dependency matrix, communication patterns and data flow (component-dependency.md)
- [x] 5. Draw the Mermaid architecture diagram: clients, routers, auth and company context, services, repositories, SQLite, clock, mail sender, .eml folder
- [x] 6. Draw the Mermaid ERD of the 10 tables in SRS section 7 with keys and relationships
- [x] 7. Validate the Mermaid syntax (node ids, relationship syntax) and add a text alternative for each diagram
- [x] 8. Check design completeness: every endpoint in SRS section 5 maps to a router, service and repository; every table to a repository; every story to components
- [x] 9. Write application-design.md consolidating the above, with the code layout and the answers below

## Questions

Please put a letter after each `[Answer]:` tag. If no option fits, choose the last option (Other) and describe what you want. Options marked **(recommended)** are my suggestion for the limited time budget.

## Question 1
How should the code be organised?

A) By feature: app/fleet, app/trips, app/mobile, app/hr, app/auth, each with its router, schemas, service and repository; shared pieces (config, database, errors, clock, i18n) in app/core **(recommended: each story touches one folder)**

B) By technical layer: app/routers, app/schemas, app/services, app/repositories, app/models

C) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 2
How should every query be kept to the caller's company?

A) Explicitly: every repository function takes company_id as a required argument and adds it to the query; the company comes from the token through one FastAPI dependency. Easy to read and to test **(recommended)**

B) Automatically: a SQLAlchemy session hook adds the company filter to every query on company-owned tables

C) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 3
Synchronous or asynchronous database access?

A) Synchronous SQLAlchemy 2.0 sessions (FastAPI runs them in its thread pool); SQLite has no real async benefit and tests stay simple **(recommended)**

B) Asynchronous SQLAlchemy with aiosqlite

C) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 4
Where do the English and Bangla error messages live? (Letter templates stay in the database, as HR edits them.)

A) A message catalogue in code: one dictionary per language keyed by error code (e.g. TRIP_BLOCKED, LICENCE_EXPIRED), with a test that every code has both languages **(recommended: errors change with code, so they are versioned with it)**

B) A database table of messages that staff can edit

C) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 5
How should idempotent mobile actions be wired?

A) An idempotency service called inside the start and complete handlers: in one transaction it looks up (user, key), replays a stored response or runs the action and stores the response **(recommended: explicit and tied to the same transaction as the trip change)**

B) A generic middleware that intercepts every POST under /mobile/v1 and stores responses

C) Other (please describe after [Answer]: tag below)

[Answer]: A

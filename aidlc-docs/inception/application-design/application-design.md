# Application Design - Acme Fleet and HR Letters API

| Field | Value |
|---|---|
| Unit | acme-api (one FastAPI app, one SQLite database) |
| Stage | INCEPTION - Application Design |
| Date | 2026-12-15 |
| Inputs | requirements.md, srs.md, stories.md, qa-checkpoints.md, application-design-plan.md |
| Details | components.md, component-methods.md, services.md, component-dependency.md |

## 1. Design Decisions

| Q | Decision | Effect |
|---|---|---|
| Q1 | Code organised by feature, shared pieces in app/core | Each story changes one feature folder |
| Q2 | company_id passed explicitly to every repository function, taken from the token by one dependency | Isolation is visible in every query and easy to test |
| Q3 | Synchronous SQLAlchemy 2.0 | Simple sessions and tests; SQLite gains nothing from async |
| Q4 | English and Bangla error messages in a code catalogue keyed by error code | Messages are versioned with the code; a test checks every code has both languages |
| Q5 | Explicit idempotency service around start and complete, in the same transaction as the trip change | A retry replays the stored answer; a blocked start is counted once |

## 2. Architecture Diagram

```mermaid
flowchart TB
    Staff["Fleet manager or HR officer<br/>office tool"]
    Phone["Driver phone app<br/>future"]
    Sched["External scheduler<br/>cron or Task Scheduler"]

    subgraph API["acme-api - FastAPI"]
        direction TB
        Docs["Swagger /docs<br/>docs/api/openapi.json"]
        StaffR["Back-office routers<br/>/api/v1"]
        MobileR["Mobile routers<br/>/mobile/v1"]
        Ctx["Auth and company context<br/>JWT to user, role, company<br/>role check"]
        Err["Error handler and i18n<br/>code, message, details<br/>en and bn"]
        Log["Request logging<br/>no personal data"]

        subgraph Services["Feature services"]
            AuthS["Auth"]
            FleetS["Fleet<br/>trucks, drivers,<br/>document check"]
            TripS["Trips<br/>assign, cancel,<br/>start, complete"]
            IdemS["Idempotency<br/>replay by user and key"]
            HomeS["Mobile home"]
            TplS["HR templates<br/>validate, render"]
            RuleS["HR rules<br/>validate, dry run, run"]
            OutS["Letters and outbox<br/>queue, send, retry"]
        end

        Repo["Repositories<br/>SQLAlchemy 2.0<br/>every query filtered by company_id"]
        Clock["Clock<br/>UTC now, Dhaka date,<br/>working days"]
        Mail["MailSender port<br/>EmlFileMailSender"]
    end

    DB[("SQLite database<br/>schema by Alembic")]
    Files[("Mail folder<br/>UTF-8 .eml files")]

    Staff -->|"HTTPS JSON + bearer token"| StaffR
    Phone -->|"HTTPS JSON + bearer token<br/>Idempotency-Key"| MobileR
    Sched -->|"POST rules/run, outbox/process"| StaffR
    StaffR --> Ctx
    MobileR --> Ctx
    Ctx --> Services
    StaffR --> AuthS
    MobileR --> AuthS
    StaffR --> FleetS
    StaffR --> TripS
    StaffR --> TplS
    StaffR --> RuleS
    StaffR --> OutS
    MobileR --> HomeS
    MobileR --> IdemS
    IdemS --> TripS
    TripS --> FleetS
    RuleS --> TplS
    RuleS --> OutS
    Services --> Repo
    Services --> Clock
    OutS --> Mail
    Repo --> DB
    Mail --> Files
    Services -.->|"AppError"| Err
```

### Text Alternative
- **Clients**: fleet managers and HR officers call /api/v1 from an office tool; drivers' phones call /mobile/v1 and send an Idempotency-Key on start and complete; an external scheduler calls the rule run and outbox endpoints with an HR token.
- **Inside acme-api**:
  - Both routers pass through the auth and company context, which turns the JWT into user, role and company and checks the role.
  - The routers call the feature services: auth, fleet, trips, idempotency, mobile home, HR templates, HR rules, and letters and outbox.
  - Idempotency wraps trip start and complete. Trips use the fleet document check. Rules use templates and queue letters in the outbox.
  - Services use company-filtered repositories, the clock (UTC now, Dhaka date, working days) and the mail sender port.
  - Errors go to one handler that writes {code, message, details} in English or Bangla. Request logging records no personal data. Swagger and docs/api/openapi.json describe every route.
- **Storage**: one SQLite database whose schema comes from Alembic migrations, and a folder of UTF-8 .eml files written by the default mail sender.

## 3. Entity Relationship Diagram (ERD)

```mermaid
erDiagram
    COMPANIES ||--o{ USERS : employs
    COMPANIES ||--o{ TRUCKS : owns
    COMPANIES ||--o{ DRIVERS : employs
    COMPANIES ||--o{ TRIPS : runs
    COMPANIES ||--o{ LETTER_TEMPLATES : defines
    COMPANIES ||--o{ LETTER_RULES : defines
    COMPANIES ||--o{ LETTERS : sends
    DRIVERS ||--o| USERS : "signs in as"
    TRUCKS ||--o{ TRIPS : "used on"
    DRIVERS ||--o{ TRIPS : drives
    DRIVERS ||--o{ BLOCKED_START_EVENTS : "is refused in"
    TRIPS ||--o{ BLOCKED_START_EVENTS : "refused start of"
    USERS ||--o{ IDEMPOTENCY_RECORDS : "sends key in"
    LETTER_TEMPLATES ||--o{ LETTER_RULES : "sent by"
    LETTER_TEMPLATES ||--o{ LETTERS : "rendered as"
    LETTER_RULES ||--o{ LETTERS : queues
    DRIVERS ||--o{ LETTERS : receives

    COMPANIES {
        int id PK
        string name UK
    }
    USERS {
        int id PK
        int company_id FK
        string username UK
        string password_hash
        string role "fleet_manager, hr_officer or driver"
        int driver_id FK "only for drivers, unique"
    }
    TRUCKS {
        int id PK
        int company_id FK
        string plate_number "unique per company"
        date registration_expiry
        date insurance_expiry
    }
    DRIVERS {
        int id PK
        int company_id FK
        string full_name "English or Bangla"
        string phone
        string email
        string language "en or bn"
        string licence_number "unique per company"
        date licence_expiry
    }
    TRIPS {
        int id PK
        int company_id FK
        int truck_id FK
        int driver_id FK
        string origin
        string destination
        date planned_date "Dhaka date"
        string status "assigned, started, completed, cancelled"
        datetime created_at "UTC"
        datetime started_at "UTC"
        datetime completed_at "UTC"
        datetime cancelled_at "UTC"
    }
    BLOCKED_START_EVENTS {
        int id PK
        int company_id FK
        int driver_id FK
        int trip_id FK
        datetime occurred_at "UTC"
        text failures "JSON list"
    }
    IDEMPOTENCY_RECORDS {
        int id PK
        int company_id FK
        int user_id FK "unique with key"
        string key
        string request_hash
        int status_code
        text response_body "JSON"
        datetime created_at "UTC"
    }
    LETTER_TEMPLATES {
        int id PK
        int company_id FK
        string key "unique per company"
        string subject_en
        text body_en
        string subject_bn
        text body_bn
        datetime updated_at "UTC"
    }
    LETTER_RULES {
        int id PK
        int company_id FK
        int template_id FK
        string name
        string fact "licence_days_to_expiry or blocked_starts"
        string op
        int value
        int window_days "working days, blocked_starts only"
        int cooldown_days "working days"
        bool active "one active per template"
        datetime created_at "UTC"
        datetime updated_at "UTC"
    }
    LETTERS {
        int id PK
        int company_id FK
        int driver_id FK
        int template_id FK
        int rule_id FK
        string language
        string subject
        text body
        string to_email
        string status "pending, sent or failed"
        int attempts
        datetime next_attempt_at "UTC"
        string last_error
        datetime created_at "UTC"
        datetime sent_at "UTC"
    }
```

### Text Alternative
- **Ownership**: every table except COMPANIES carries company_id, and a company has many users, trucks, drivers, trips, templates, rules and letters.
- **Trips**: a driver may have one user account for signing in. A trip links one truck and one driver.
- **Blocked starts**: a blocked-start event belongs to one driver and one trip.
- **Idempotency**: an idempotency record belongs to one user and is unique by (user_id, key).
- **Letters**: a template is used by rules (at most one active per template) and rendered into letters. A rule queues letters, and each letter goes to one driver.
- **Unique keys**: plate_number and licence_number per company, template key per company, username globally.
- **Time**: all timestamps are UTC; planned_date and expiry dates are Dhaka calendar dates.

## 4. Components Summary

| ID | Component | Folder | Owns tables | Routes |
|---|---|---|---|---|
| C-01 | Core | app/core | - | - |
| C-02 | Auth | app/auth | companies, users | /api/v1/auth/login |
| C-03 | Fleet | app/fleet | trucks, drivers | /api/v1/trucks, /api/v1/drivers |
| C-04 | Trips | app/trips | trips, blocked_start_events | /api/v1/trips |
| C-05 | Idempotency | app/idempotency | idempotency_records | - |
| C-06 | Mobile | app/mobile | - | /mobile/v1/auth/login, /me, /trips/{id}/start, /trips/{id}/complete |
| C-07 | HR Templates | app/hr | letter_templates | /api/v1/hr/templates |
| C-08 | HR Rules | app/hr | letter_rules | /api/v1/hr/rules, /dry-run, /{id}/dry-run, /run |
| C-09 | HR Letters and Outbox | app/hr | letters | /api/v1/hr/letters, /{id}/retry, /api/v1/hr/outbox/process |
| C-10 | Seed | app/seed.py | - | - |
| C-11 | Migrations | alembic/ | all | - |

Method signatures are in component-methods.md, orchestration flows F-01 to F-07 are in services.md, and the dependency matrix and data flows are in component-dependency.md.

## 5. Code Layout

```
acme-fleet-hr/
  app/
    main.py                 create_app(): routers, error handlers, logging
    core/                   config, database, errors, i18n, clock, dates,
                            security, pagination, logging
    auth/                   models, schemas, repository, service,
                            dependencies, router
    fleet/                  models, schemas, repository, service,
                            documents, router
    trips/                  models, schemas, repository, service, router
    idempotency/            models, repository, service
    mobile/                 schemas, service, router
    hr/                     models, schemas, repository, template_engine,
                            templates_service, rules_service, evaluator,
                            letters_service, mail, router
    seed.py                 python -m app.seed
  alembic/                  env.py, versions/0001_initial.py
  alembic.ini
  docs/api/openapi.json     exported by python -m app.export_openapi
  tests/
    conftest.py             fresh SQLite per test, FixedClock, fake mail sender
    unit/                   business rules (QA-80 to QA-91)
    api/                    endpoint tests (QA-01 to QA-79, QA-92 to QA-98)
  .env.example  Makefile  pyproject.toml  README.md  SUBMISSION.md
```

## 6. Design Completeness Check

| Check | Result |
|---|---|
| Every endpoint in SRS section 5 has a router, service and repository | Yes: 31 operations mapped in section 4 and component-methods.md |
| Every table in SRS section 7 has an owning component and appears in the ERD | Yes: 10 tables |
| Every story maps to components | US-01 C-03; US-02 C-03, C-04; US-03 C-06, C-03; US-04 C-06, C-05, C-04; US-05 C-02 and all repositories; US-06 C-07, C-08; US-07 C-08, C-07, C-09; US-08 C-09 |
| Every SRS decision has a home | D-01 core.dates and fleet.documents; D-02, D-03 hr rules schemas and service; D-04, D-08 core.dates and hr evaluator; D-05 trips service; D-06 idempotency service; D-07 hr template_engine; D-09 auth dependency and repositories |
| Dependency cycles | None (component-dependency.md) |

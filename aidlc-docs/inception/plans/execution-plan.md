# Execution Plan

Project: Acme Logistics - Fleet and HR letters (project-3)
Stage: INCEPTION - Workflow Planning
Inputs: requirements.md, brd.md, prd.md, srs.md, personas.md, epics.md, stories.md, qa-checkpoints.md, HR module common instructions

## Detailed Analysis Summary

### Change Impact Assessment
- **User-facing changes**: Yes. A new back-office API for fleet managers and HR officers, and a new driver API under /mobile/v1.
- **Structural changes**: Yes. A new service: FastAPI app with routers, services, repositories, a clock and a mail sender.
- **Data model changes**: Yes. A new SQLite schema with 10 tables, created by Alembic migrations.
- **API changes**: Yes. 31 new operations (27 under /api/v1, 4 under /mobile/v1), documented in docs/api/openapi.json with examples.
- **NFR impact**: Yes. Company isolation, role checks, idempotency, Dhaka time and working days, UTF-8 Bangla, no personal data in logs, tests with coverage and linter.

### Risk Assessment
- **Risk Level**: Medium. Several subtle rules (expiry day, Dhaka midnight, working days, idempotency, cool-down) on a limited time budget.
- **Rollback Complexity**: Easy. Greenfield, local SQLite, no deployment.
- **Testing Complexity**: Moderate. 98 QA checkpoints, a fixed clock and a fake mail sender make them deterministic.

## Workflow Visualization

```mermaid
flowchart TD
    Start(["User Request"])

    subgraph INCEPTION["INCEPTION PHASE"]
        WD["Workspace Detection<br/><b>COMPLETED</b>"]
        RE["Reverse Engineering<br/><b>SKIP</b>"]
        RA["Requirements Analysis<br/><b>COMPLETED</b>"]
        US["User Stories<br/><b>COMPLETED</b>"]
        WP["Workflow Planning<br/><b>IN PROGRESS</b>"]
        AD["Application Design<br/><b>EXECUTE</b>"]
        UG["Units Generation<br/><b>SKIP</b>"]
    end

    subgraph CONSTRUCTION["CONSTRUCTION PHASE"]
        FD["Functional Design<br/><b>SKIP</b>"]
        NFRA["NFR Requirements<br/><b>SKIP</b>"]
        NFRD["NFR Design<br/><b>SKIP</b>"]
        ID["Infrastructure Design<br/><b>SKIP</b>"]
        CG["Code Generation<br/>(Planning + Generation)<br/><b>EXECUTE</b>"]
        BT["Build and Test<br/><b>EXECUTE</b>"]
    end

    subgraph OPERATIONS["OPERATIONS PHASE"]
        OPS["Operations<br/><b>PLACEHOLDER</b>"]
    end

    Start --> WD
    WD --> RA
    RA --> US
    US --> WP
    WP --> AD
    AD --> CG
    CG --> BT
    BT -.-> OPS
    BT --> End(["Complete"])

    style WD fill:#4CAF50,stroke:#1B5E20,stroke-width:3px,color:#fff
    style RA fill:#4CAF50,stroke:#1B5E20,stroke-width:3px,color:#fff
    style US fill:#4CAF50,stroke:#1B5E20,stroke-width:3px,color:#fff
    style WP fill:#4CAF50,stroke:#1B5E20,stroke-width:3px,color:#fff
    style CG fill:#4CAF50,stroke:#1B5E20,stroke-width:3px,color:#fff
    style BT fill:#4CAF50,stroke:#1B5E20,stroke-width:3px,color:#fff
    style AD fill:#FFA726,stroke:#E65100,stroke-width:3px,stroke-dasharray: 5 5,color:#000
    style RE fill:#BDBDBD,stroke:#424242,stroke-width:2px,stroke-dasharray: 5 5,color:#000
    style UG fill:#BDBDBD,stroke:#424242,stroke-width:2px,stroke-dasharray: 5 5,color:#000
    style FD fill:#BDBDBD,stroke:#424242,stroke-width:2px,stroke-dasharray: 5 5,color:#000
    style NFRA fill:#BDBDBD,stroke:#424242,stroke-width:2px,stroke-dasharray: 5 5,color:#000
    style NFRD fill:#BDBDBD,stroke:#424242,stroke-width:2px,stroke-dasharray: 5 5,color:#000
    style ID fill:#BDBDBD,stroke:#424242,stroke-width:2px,stroke-dasharray: 5 5,color:#000
    style OPS fill:#BDBDBD,stroke:#424242,stroke-width:2px,stroke-dasharray: 5 5,color:#000
    style Start fill:#CE93D8,stroke:#6A1B9A,stroke-width:3px,color:#000
    style End fill:#CE93D8,stroke:#6A1B9A,stroke-width:3px,color:#000
    style INCEPTION fill:#BBDEFB,stroke:#1565C0,stroke-width:3px,color:#000
    style CONSTRUCTION fill:#C8E6C9,stroke:#2E7D32,stroke-width:3px,color:#000
    style OPERATIONS fill:#FFF59D,stroke:#F57F17,stroke-width:3px,color:#000

    linkStyle default stroke:#333,stroke-width:2px
```

### Text Alternative
```
Phase 1: INCEPTION
- Workspace Detection (COMPLETED)
- Reverse Engineering (SKIP - greenfield)
- Requirements Analysis (COMPLETED)
- User Stories (COMPLETED)
- Workflow Planning (IN PROGRESS)
- Application Design (EXECUTE)
- Units Generation (SKIP)
Phase 2: CONSTRUCTION (one unit: acme-api)
- Functional Design (SKIP)
- NFR Requirements (SKIP)
- NFR Design (SKIP)
- Infrastructure Design (SKIP)
- Code Generation (EXECUTE)
- Build and Test (EXECUTE)
Phase 3: OPERATIONS
- Operations (PLACEHOLDER)
```

## Phases to Execute

### INCEPTION PHASE
- [x] Workspace Detection (COMPLETED)
- [x] Reverse Engineering (SKIPPED - greenfield)
- [x] Requirements Analysis (COMPLETED)
- [x] User Stories (COMPLETED)
- [x] Execution Plan (IN PROGRESS)
- [ ] Application Design - EXECUTE
  - **Rationale**: New service with several components (auth, fleet, trips, idempotency, rules, outbox) whose boundaries and dependencies need defining; the HR module rules also require a Mermaid architecture diagram and a Mermaid ERD in inception/application-design/ before code starts.
- [ ] Units Generation - SKIP
  - **Rationale**: One FastAPI app, one database, one deployable unit (acme-api); splitting it would add ceremony without benefit.

### CONSTRUCTION PHASE
- [ ] Functional Design - SKIP
  - **Rationale**: The business rules are already specified at design depth: SRS sections 3 and 4 (D-01 to D-09), the ERD from Application Design, and the unit-level QA checkpoints QA-80 to QA-91 with exact examples.
- [ ] NFR Requirements - SKIP
  - **Rationale**: Tech stack is fixed (Python 3.13, FastAPI, SQLite, Alembic, pytest, ruff) and NFR-01 to NFR-15 are already written.
- [ ] NFR Design - SKIP
  - **Rationale**: NFR Requirements is skipped; the few NFR patterns (idempotency store, outbox, clock port, log filter) are covered in Application Design.
- [ ] Infrastructure Design - SKIP
  - **Rationale**: Runs locally with SQLite; no Docker, no cloud resources.
- [ ] Code Generation - EXECUTE (ALWAYS)
  - **Rationale**: Implementation of acme-api: Alembic migrations, seed, endpoints, docs/api/openapi.json, .env.example, README.md, Makefile, SUBMISSION.md, tests in tests/unit and tests/api.
- [ ] Build and Test - EXECUTE (ALWAYS)
  - **Rationale**: Run `make test` (all 98 QA checkpoints, coverage report) and `ruff check .`; write the build and test instructions.

### OPERATIONS PHASE
- [ ] Operations - PLACEHOLDER
  - **Rationale**: Future deployment and monitoring workflows.

## Estimated Timeline
- **Total Stages Remaining**: 3 (Application Design, Code Generation, Build and Test)
- **Estimated Duration**: Application Design about 20 minutes; Code Generation about 2 hours; Build and Test about 30 minutes

## Success Criteria
- **Primary Goal**: A working backend that meets the six brief items and the HR module rules.
- **Key Deliverables**: acme-api source, Alembic migrations, seed command, docs/api/openapi.json, .env.example, README.md, Makefile, SUBMISSION.md, tests in tests/unit and tests/api, Mermaid architecture diagram and ERD.
- **Quality Gates**: G-01 to G-06 in qa-checkpoints.md: all tests pass, coverage of at least 80%, ruff clean, OpenAPI file matches the app, every endpoint tested with good and bad input, every story scenario has its test.

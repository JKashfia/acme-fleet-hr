# AI-DLC State Tracking

## Project Information
- **Project Name**: Acme Logistics - Fleet and HR letters (project-3)
- **Project Type**: Greenfield
- **Start Date**: 2026-12-11T10:11:40Z
- **Current Phase**: OPERATIONS (placeholder) - workflow complete
- **Current Stage**: Workflow complete (Build and Test approved 2026-12-15T12:48:03Z; Operations is a placeholder)
- **Course instructions**: C:\Users\BS01449\Downloads\hr-module-common-instructions.md (applies to every HR project)
- **Brief**: docs-input/hr-question-paper-project-3.md
- **Time Budget**: 4 hours total (keep scope small)

## Workspace State
- **Existing Code**: Yes (generated in Code Generation)
- **Programming Languages**: Python 3.13
- **Build System**: pip with pinned requirements, Alembic, Makefile
- **Project Structure**: FastAPI app in app/, tests in tests/, migrations in alembic/
- **Reverse Engineering Needed**: No
- **Workspace Root**: C:\Users\BS01449\Documents\acme-fleet-hr

## Fixed Constraints (from user)
- Python 3.13, FastAPI, SQLite. No Docker, no frontend.
- REST API plus a versioned mobile API under /mobile/v1.
- All documents in aidlc-docs/ (not _bmad-output).
- Business documents (requirements, BRD, PRD, SRS, personas, epics, user stories with Given/When/Then, QA checkpoints) are written by BMAD agents, carry a "BMAD agent:" line naming the agent, and are saved as .md in aidlc-docs/inception/...; an Excel copy with the same name sits at the top of aidlc-docs/ (e.g. aidlc-docs/brd.xlsx; change question CQ2), generated with `.venv/Scripts/python tools/md_to_xlsx.py --out-dir aidlc-docs FILE.md` and regenerated whenever the .md changes.
- No git commit / git push by the AI.
- Every question goes in an [Answer]: line; wait for answers.
- No starter repo: AI-DLC standard paths; SUBMISSION.md and Makefile (install, test) created from the instructions' sample (CQ3). Alembic migrations (CQ4). A manager's team = their whole company (CQ5). Rule cool-down and blocked-start window in working days, Sun-Thu (CQ1).
- HR module common instructions (adopted 2026-12-14T13:22:35Z) apply: Mermaid architecture + ERD in inception/application-design/, committed OpenAPI file, migrations + seed, .env.example, paged/sorted/filtered lists, 422 naming fields, no PII in logs, working days Fri/Sat weekend, Bangla search, tests named after acceptance criteria with coverage + linter, README (Setup/Usage/Test), SUBMISSION.md, no extra documents.

## Code Location Rules
- **Application Code**: Workspace root (NEVER in aidlc-docs/)
- **Documentation**: aidlc-docs/ only
- **Structure patterns**: See code-generation.md Critical Rules

## Extension Configuration
| Extension | Enabled | Decided At |
|---|---|---|
| Security Baseline | No | Requirements Analysis (Q18: B) |
| Resiliency Baseline | No | Requirements Analysis (Q19: B) |
| Property-Based Testing | No | Requirements Analysis (Q20: C) |

## Business Documents (BMAD)
| Document | BMAD agent | Markdown (under aidlc-docs/) | Excel copy (top of aidlc-docs/) |
|---|---|---|---|
| Requirements | Mary (Business Analyst) | inception/requirements/requirements.md | requirements.xlsx |
| BRD | Mary (Business Analyst) | inception/requirements/brd.md | brd.xlsx |
| PRD | John (Product Manager) | inception/requirements/prd.md | prd.xlsx |
| SRS | Winston (Architect) | inception/requirements/srs.md | srs.xlsx |
| Personas | Sally (UX Designer) | inception/user-stories/personas.md | personas.xlsx |
| Epics | John (Product Manager) | inception/user-stories/epics.md | epics.xlsx |
| User stories (Given/When/Then) | Bob (Scrum Master) | inception/user-stories/stories.md | stories.xlsx |
| QA checkpoints | Quinn (QA Engineer) | inception/user-stories/qa-checkpoints.md | qa-checkpoints.xlsx |

## Execution Plan Summary (approved 2026-12-15T05:32:28Z)
- **Stages to Execute**: Application Design, Code Generation, Build and Test
- **Stages to Skip**: Reverse Engineering (greenfield), Units Generation (single unit), Functional Design, NFR Requirements, NFR Design, Infrastructure Design (reasons in inception/plans/execution-plan.md)

## Stage Progress
### INCEPTION PHASE
- [x] Workspace Detection (2026-12-11T10:11:40Z)
- [-] Reverse Engineering (SKIPPED - greenfield)
- [x] Requirements Analysis (approved 2026-12-11T13:52:21Z; amended for HR module instructions and re-approved 2026-12-14T13:45:19Z)
- [x] User Stories (approved with edits 2026-12-14T13:58:29Z)
- [x] Workflow Planning (approved 2026-12-15T05:32:28Z)
- [x] Application Design (approved 2026-12-15T06:42:19Z)
- [-] Units Generation - SKIP (single unit acme-api)

### CONSTRUCTION PHASE (one unit: acme-api)
- [-] Functional Design - SKIP (rules specified in SRS D-01 to D-09 and QA-80 to QA-91)
- [-] NFR Requirements - SKIP (stack fixed, NFRs written)
- [-] NFR Design - SKIP (NFR Requirements skipped; patterns covered in Application Design)
- [-] Infrastructure Design - SKIP (local SQLite, no Docker or cloud)
- [x] Code Generation - EXECUTE (COMPLETE - code approved 2026-12-15T12:29:00Z)
- [x] Build and Test - EXECUTE (COMPLETE 2026-12-15T12:34:31Z; approved 2026-12-15T12:48:03Z; instructions and results in construction/build-and-test/)

### OPERATIONS PHASE
- [-] Operations (placeholder in AI-DLC; no activities, workflow ends after Build and Test)

# Component Dependencies

## Dependency Matrix

Read across: the row component depends on (calls) the column component.

| Depends on: | Core | Auth | Fleet | Trips | Idempotency | Mobile | HR Templates | HR Rules | HR Letters |
|---|---|---|---|---|---|---|---|---|---|
| Core | - | | | | | | | | |
| Auth | Yes | - | | | | | | | |
| Fleet | Yes | Yes | - | | | | | | |
| Trips | Yes | Yes | Yes | - | | | | | |
| Idempotency | Yes | Yes | | | - | | | | |
| Mobile | Yes | Yes | Yes | Yes | Yes | - | | | |
| HR Templates | Yes | Yes | | | | | - | | |
| HR Rules | Yes | Yes | Yes | Yes | | | Yes | - | Yes |
| HR Letters | Yes | Yes | Yes | | | | Yes | | - |

There are no cycles. Core depends on nothing, and features depend only on components above them in the table. HR Rules reads Trips only for the blocked-start count.

## Communication Patterns

| From | To | Pattern | Data |
|---|---|---|---|
| Any router | Auth dependencies | FastAPI dependency | Bearer token in, CurrentUser out |
| Any service | Repositories | In-process function call with company_id | SQLAlchemy models |
| Mobile router | Idempotency service | In-process call wrapping the trip action | StoredResponse (status, body) |
| Trip service | Fleet documents | In-process call | Driver, truck, date in; failures out |
| Rule service | Trips repository | In-process call | Driver id and window start in; count out |
| Rule service | Letters service | In-process call inside the run transaction | Rendered letter values |
| Letters service | MailSender port | In-process call; MailError on failure | To, subject, body |
| EmlFileMailSender | File system | Writes one .eml file per letter (UTF-8) | MIME message |
| Repositories | SQLite | SQLAlchemy 2.0, synchronous | SQL |

There are no network calls between components, no message broker and no background thread. The scheduler is external and calls the run and outbox endpoints.

## Data Flow

### Trip start (US-04)

```mermaid
sequenceDiagram
    participant Phone as Driver phone
    participant MR as Mobile router
    participant IS as Idempotency service
    participant TS as Trip service
    participant FD as Fleet documents
    participant DB as SQLite
    Phone->>MR: POST /mobile/v1/trips/7/start (Idempotency-Key K1)
    MR->>IS: run_idempotent(user, K1, hash, action)
    IS->>DB: find record (user, K1)
    alt record exists with same hash
        IS-->>MR: stored response (replayed)
    else no record
        IS->>TS: start_trip(company, driver, 7, now)
        TS->>FD: check_documents(driver, truck, Dhaka date)
        alt a document is not valid
            TS->>DB: insert blocked start event
            TS-->>IS: 422 TRIP_BLOCKED
        else all valid
            TS->>DB: update trip to started
            TS-->>IS: 200 trip
        end
        IS->>DB: insert record (user, K1, hash, response) and commit
        IS-->>MR: response
    end
    MR-->>Phone: response in the driver's language
```

Text alternative: the phone sends start with key K1. If a record for (user, K1) with the same request hash exists, its stored response is returned. Otherwise the trip service checks the documents on today's Dhaka date. On failure it records one blocked-start event and the result is 422; on success the trip becomes started. The result and the record for K1 are committed together, and the response goes back in the driver's language.

### Rule run to delivery (US-07, US-08)

```mermaid
flowchart LR
    HR["HR officer"] -->|"POST rules/run"| RS["Rule service"]
    RS -->|"fact values"| TR["Trips repository"]
    RS -->|"cool-down check"| LR["Letters repository"]
    RS -->|"render en or bn"| TE["Template engine"]
    RS -->|"queue pending letter"| LR
    HR -->|"POST outbox/process"| OS["Outbox service"]
    OS -->|"due letters"| LR
    OS -->|"send"| MS["MailSender"]
    MS -->|"UTF-8 eml file"| FS["Mail folder"]
    OS -->|"sent, retry or failed"| LR
```

Text alternative: the HR officer runs the rules. The rule service gets fact values from the trips repository, checks the cool-down in the letters repository, renders the letter in the driver's language and queues it as pending. Processing the outbox picks due letters, sends each through the MailSender (which writes a UTF-8 .eml file), and marks it sent, scheduled for retry, or failed.

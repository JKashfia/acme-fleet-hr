# Component Methods

Signatures are Python 3.13 with type hints. `Session` is a synchronous SQLAlchemy 2.0 session (answer Q3 A). Every repository function that reads or writes company-owned data takes `company_id` as a required argument (answer Q2 A). Business rules are referenced to the SRS rather than repeated.

## C-01 Core

| Module | Signature | Purpose |
|---|---|---|
| config | `get_settings() -> Settings` | Settings from the environment: database_url, jwt_secret, jwt_expires_minutes, mail_output_dir, mail_fail_mode, log_level |
| database | `get_session() -> Iterator[Session]` | One session per request (FastAPI dependency) |
| errors | `class AppError(Exception): code: str; status: int; details: dict` | Raised by services; turned into {code, message, details} |
| errors | `install_error_handlers(app: FastAPI) -> None` | Handlers for AppError, validation errors (422 with details.fields) and unexpected errors (500, no trace) |
| i18n | `message(code: str, language: str, **values) -> str` | English or Bangla text for an error code (answer Q4 A) |
| clock | `class Clock(Protocol): def now_utc(self) -> datetime` | Current time; SystemClock in the app, FixedClock in tests |
| dates | `dhaka_date(moment_utc: datetime) -> date` | Dhaka calendar date (NFR-02) |
| dates | `is_valid_on(expiry: date, day: date) -> bool` | True only if day is before expiry (D-01) |
| dates | `is_working_day(day: date) -> bool` | Sunday to Thursday (D-08) |
| dates | `working_window_start(today: date, working_days: int) -> date` | First day of a window of N working days ending today (D-08) |
| dates | `cool_down_next_date(sent_on: date, working_days: int) -> date` | First date a letter may be sent again (D-04) |
| dates | `to_dhaka_iso(moment_utc: datetime) -> str` | ISO 8601 text with +06:00 |
| security | `hash_password(password: str) -> str`; `verify_password(password: str, hashed: str) -> bool` | PBKDF2-SHA256 with a random salt |
| security | `create_token(claims: TokenClaims, now: datetime) -> str`; `decode_token(token: str, now: datetime) -> TokenClaims` | Signed JWT with expiry |
| pagination | `paginate(query: Select, page: int, page_size: int, sort: str, allowed: dict[str, ColumnElement]) -> Page` | Paged, sorted list (SRS-LST-01) |
| logging | `install_request_logging(app: FastAPI) -> None` | Logs method, path template, status, duration, user id, company id only (SRS-LOG-01) |

## C-02 Auth

| Module | Signature | Purpose |
|---|---|---|
| service | `login_staff(session: Session, username: str, password: str, now: datetime) -> LoginResult` | Staff login (SRS-AUTH-01) |
| service | `login_driver(session: Session, username: str, password: str, now: datetime) -> DriverLoginResult` | Driver login with driver id and language (SRS-AUTH-02) |
| dependencies | `get_current_user(token: str, settings: Settings, clock: Clock) -> CurrentUser` | CurrentUser(user_id, role, company_id, driver_id, language); 401 AUTH_REQUIRED if missing or invalid |
| dependencies | `require_role(*roles: Role) -> Callable[..., CurrentUser]` | 403 FORBIDDEN for any other role |
| repository | `get_user_by_username(session: Session, username: str) -> User or None` | Lookup for login (username is unique across companies) |

## C-03 Fleet

| Module | Signature | Purpose |
|---|---|---|
| service | `create_truck(session, company_id: int, data: TruckCreate) -> Truck` | 409 DUPLICATE on plate |
| service | `update_truck(session, company_id: int, truck_id: int, data: TruckUpdate) -> Truck` | 404 if not in company |
| service | `list_trucks(session, company_id: int, q: str or None, page: PageParams) -> Page[Truck]` | Search by plate |
| service | `create_driver(...)`, `update_driver(...)`, `list_drivers(..., q)`, `get_driver(...)` | Same pattern for drivers; search by name, Bangla included |
| repository | `get_truck(session, company_id: int, truck_id: int) -> Truck or None`; `get_driver(session, company_id: int, driver_id: int) -> Driver or None` | Company-scoped lookups |
| documents | `check_documents(driver: Driver, truck: Truck, day: date) -> list[DocumentFailure]` | Each failing document with code and expiry date (SRS-TRP-02) |

## C-04 Trips

| Module | Signature | Purpose |
|---|---|---|
| service | `assign_trip(session, company_id: int, data: TripCreate, today: date) -> Trip` | 422 PLANNED_DATE_IN_PAST or TRIP_BLOCKED; 404 for foreign truck or driver |
| service | `cancel_trip(session, company_id: int, trip_id: int, now: datetime) -> Trip` | Only from assigned; else 409 TRIP_INVALID_STATE |
| service | `list_trips(session, company_id: int, filters: TripFilters, page: PageParams) -> Page[Trip]` | Filters by status, driver, planned date range |
| service | `start_trip(session, company_id: int, driver_id: int, trip_id: int, now: datetime) -> Trip` | Checks documents on the Dhaka date; on failure records a blocked start, then raises TRIP_BLOCKED; 409 DRIVER_BUSY or TRUCK_BUSY |
| service | `complete_trip(session, company_id: int, driver_id: int, trip_id: int, now: datetime) -> Trip` | Only from started |
| repository | `record_blocked_start(session, company_id: int, driver_id: int, trip_id: int, failures: list, now: datetime) -> None` | One event per refused start |
| repository | `count_blocked_starts(session, company_id: int, driver_id: int, since_utc: datetime) -> int` | Used by the blocked_starts fact |

## C-05 Idempotency

| Module | Signature | Purpose |
|---|---|---|
| service | `request_hash(method: str, path: str, body: bytes) -> str` | SHA-256 of the request |
| service | `run_idempotent(session, user: CurrentUser, key: str or None, req_hash: str, action: Callable[[], StoredResponse]) -> StoredResponse` | 400 IDEMPOTENCY_KEY_REQUIRED if no key; replay if (user, key) exists with the same hash; 409 IDEMPOTENCY_KEY_REUSED if the hash differs; otherwise run the action (success or AppError) and store its status and body in the same transaction |

## C-06 Mobile

| Module | Signature | Purpose |
|---|---|---|
| service | `home(session, user: CurrentUser, now: datetime) -> MobileHome` | Profile, licence status, assigned and started trips with truck document status, server_date_dhaka (SRS-MOB-01) |
| router | `start(trip_id: int, idempotency_key: str or None, ...) -> Response` | Wraps trips.start_trip in run_idempotent; sets Idempotent-Replayed on replays |
| router | `complete(trip_id: int, idempotency_key: str or None, ...) -> Response` | Same for complete_trip |

## C-07 HR Templates

| Module | Signature | Purpose |
|---|---|---|
| engine | `validate_template(texts: dict[str, str]) -> list[TemplateProblem]` | Unknown placeholders, unbalanced braces, empty texts, per field (D-07) |
| engine | `render(text: str, values: dict[str, str]) -> str` | Plain replacement of allowed placeholders; values never re-scanned |
| engine | `letter_values(driver: Driver, company: Company, fact_value: int, window_days: int or None, today: date, language: str) -> dict[str, str]` | Placeholder values; Bangla digits in Bangla dates |
| service | `create_template(...)`, `update_template(...)`, `list_templates(...)`, `get_template(...)` | Company-scoped CRUD; 422 TEMPLATE_INVALID |

## C-08 HR Rules

| Module | Signature | Purpose |
|---|---|---|
| schemas | `RuleCondition` (Pydantic model with a validator per fact) | D-02 validation, errors naming condition.* fields |
| service | `create_rule(...)`, `update_rule(...)`, `list_rules(...)`, `get_rule(...)` | CRUD with RULE_CONFLICT check (D-03) |
| evaluator | `fact_value(session, company_id: int, driver: Driver, condition: RuleCondition, now: datetime) -> int` | licence_days_to_expiry in calendar days; blocked_starts over the working-day window |
| evaluator | `matches(value: int, op: str, threshold: int) -> bool` | Comparison operators |
| evaluator | `decide(session, company_id: int, rule: Rule, driver: Driver, now: datetime) -> Decision` | Send or skip with reason, including the cool-down next date |
| service | `dry_run(session, company_id: int, rule: Rule or RuleDraft, now: datetime) -> RunReport` | Read-only report (SRS-RUL-05) |
| service | `run_all(session, company_id: int, now: datetime) -> RunReport` | All active rules in one write transaction; queues letters (SRS-RUL-06) |

## C-09 HR Letters and Outbox

| Module | Signature | Purpose |
|---|---|---|
| service | `queue_letter(session, company_id: int, driver: Driver, rule: Rule, template: Template, values: dict, now: datetime) -> Letter` | Rendered in the driver's language |
| service | `process_outbox(session, sender: MailSender, now: datetime) -> OutboxResult` | Sends due letters; retry schedule (SRS-OUT-03) |
| service | `next_attempt_delay(attempts: int) -> timedelta or None` | 1, 5, 15, 60 minutes; None means failed |
| service | `list_letters(session, company_id: int, filters: LetterFilters, page: PageParams) -> Page[Letter]` | Filter by status and driver |
| service | `retry_letter(session, company_id: int, letter_id: int, now: datetime) -> Letter` | Failed back to pending, attempts reset |
| mail | `class MailSender(Protocol): def send(self, to: str, subject: str, body: str) -> None` | Port; raises MailError on failure |
| mail | `class EmlFileMailSender(MailSender)` | Writes UTF-8 .eml files to mail_output_dir; fails when mail_fail_mode is "always" |

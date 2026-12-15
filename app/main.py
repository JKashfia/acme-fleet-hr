"""Application factory: routers, error handlers, request logging and the API document."""

from fastapi import FastAPI

from app.auth.router import router as auth_router
from app.core.errors import install_error_handlers
from app.core.logging import configure_logging, install_request_logging
from app.core.openapi import install_openapi_examples
from app.fleet.router import router as fleet_router
from app.hr.router import router as hr_router
from app.mobile.router import router as mobile_router
from app.trips.router import router as trips_router

DESCRIPTION = """\
Fleet and HR letters for Acme Logistics.

* **Back office** under `/api/v1`: fleet managers keep trucks, drivers and trips;
  HR officers keep letter templates and rules and send letters.
* **Mobile** under `/mobile/v1`: drivers see their home screen and start and
  complete trips. Start and complete need an `Idempotency-Key` header.

Log in, then send the header `Authorization: Bearer` followed by the token. Every
error has the body `{code, message, details}`. Times are stored in UTC and returned
in Dhaka time (+06:00); dates are Dhaka calendar dates. Lists take `page`,
`page_size` (up to 100) and `sort` (a field name, `-` for descending).
"""

TAGS = [
    {"name": "Auth", "description": "Staff login."},
    {"name": "Trucks", "description": "Fleet managers: trucks and their document expiry dates."},
    {"name": "Drivers", "description": "Fleet managers write; HR officers read."},
    {"name": "Trips", "description": "Fleet managers: assign, list and cancel trips."},
    {"name": "Mobile", "description": "Drivers: login, home screen, start and complete."},
    {"name": "HR templates", "description": "HR officers: bilingual letter templates."},
    {"name": "HR rules", "description": "HR officers: letter rules, dry run and run."},
    {"name": "HR letters", "description": "HR officers: letters, retry and the outbox."},
]


def create_app() -> FastAPI:
    configure_logging()
    app = FastAPI(
        title="Acme Fleet and HR Letters API",
        version="1.0.0",
        description=DESCRIPTION,
        openapi_tags=TAGS,
    )
    install_error_handlers(app)
    install_request_logging(app)
    app.include_router(auth_router)
    app.include_router(fleet_router)
    app.include_router(trips_router)
    app.include_router(mobile_router)
    app.include_router(hr_router)
    install_openapi_examples(app)
    return app


app = create_app()

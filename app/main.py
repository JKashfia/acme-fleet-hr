"""Application factory: routers, error handlers and request logging."""

from fastapi import FastAPI

from app.auth.router import router as auth_router
from app.core.errors import install_error_handlers
from app.core.logging import configure_logging, install_request_logging
from app.fleet.router import router as fleet_router
from app.hr.router import router as hr_router
from app.mobile.router import router as mobile_router
from app.trips.router import router as trips_router


def create_app() -> FastAPI:
    configure_logging()
    app = FastAPI(
        title="Acme Fleet and HR Letters API",
        version="1.0.0",
        description=(
            "Back-office REST API under /api/v1 for fleet managers and HR officers, "
            "and a versioned mobile API under /mobile/v1 for drivers. Times are stored "
            "in UTC and returned in Dhaka time (+06:00)."
        ),
    )
    install_error_handlers(app)
    install_request_logging(app)
    app.include_router(auth_router)
    app.include_router(fleet_router)
    app.include_router(trips_router)
    app.include_router(mobile_router)
    app.include_router(hr_router)
    return app


app = create_app()

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from attendance import __version__
from attendance.api.routes import admin, health, me, web
from attendance.config import get_settings
from attendance.domain.errors import DomainError
from attendance.logging_config import configure_logging


def create_app() -> FastAPI:
    configure_logging(get_settings().log_level)
    app = FastAPI(title="Attendance", version=__version__)
    app.include_router(health.router)
    app.include_router(admin.router)
    app.include_router(me.router)
    if get_settings().app_env != "production":
        app.include_router(web.router)

    @app.exception_handler(DomainError)
    async def handle_domain_error(_: Request, exc: DomainError) -> JSONResponse:
        return JSONResponse(status_code=exc.status, content={"code": exc.code, "detail": str(exc)})

    return app

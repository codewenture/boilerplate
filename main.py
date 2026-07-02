"""FastAPI application entry point."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config.logging import setup_logging
from config.settings import Settings, get_settings
from core.http.exceptions import register_exception_handlers
from core.http.middleware import RequestLoggingMiddleware
from core.http.response import CamelJSONResponse
import src.permissions  # noqa: F401 — registers ROLE_PERMISSIONS at startup
from src.account.controllers.admin import router as account_admin_router
from src.account.controllers.auth import router as auth_router

setup_logging()

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    logger.info("Starting %s v%s", settings.APP_TITLE, settings.APP_VERSION)
    logger.info("Debug mode: %s | env: %s", settings.DEBUG, settings.APP_ENV)
    yield
    logger.info("Shutting down %s", settings.APP_TITLE)


def _configure_cors(app: FastAPI, settings: Settings) -> None:
    origins = settings.allowed_origins_list
    if origins:
        app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
    else:
        app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=False, allow_methods=["*"], allow_headers=["*"])


def _register_health(app: FastAPI, settings: Settings) -> None:
    @app.get("/health", tags=["health"])
    async def health_check():
        health: dict = {"status": "ok", "version": settings.APP_VERSION, "env": settings.APP_ENV, "database": "unconfigured"}
        from config.db import get_db_settings
        if get_db_settings().DB_NAME:
            try:
                from sqlalchemy import text
                from db.database import AsyncSessionLocal
                async with AsyncSessionLocal() as session:
                    await session.execute(text("SELECT 1"))
                health["database"] = "ok"
            except Exception as exc:
                logger.warning("Health check DB ping failed: %s", exc)
                health["database"] = "unreachable"
                health["status"] = "degraded"
        return health


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.APP_TITLE,
        version=settings.APP_VERSION,
        default_response_class=CamelJSONResponse,
        lifespan=lifespan,
    )
    _configure_cors(app, settings)
    app.add_middleware(RequestLoggingMiddleware)
    register_exception_handlers(app)
    app.include_router(auth_router)
    app.include_router(account_admin_router)
    _register_health(app, settings)
    return app


app = create_app()

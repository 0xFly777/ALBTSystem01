import asyncio
import json
import logging
import os
import secrets
import sqlite3
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, Response
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.base import RequestResponseEndpoint

from .backtest import router as backtest_api
from .config import APP_NAME, APP_VERSION, FRONTEND_DIST, SafetyStatus, Settings, SettingsPatch, resolve_data_dir, validate_data_dir
from .database import Database
from .hyperliquid import MarketCollector
from .market import MarketRepository
from .market_api import router as market_api
from .replay import ReplayStore, router as replay_api
from .rule_comparison import router as rule_comparison_api
from .security import is_local_request, require_session
from .structure import router as structure_api

LOGGER = logging.getLogger("uvicorn.error")
API_PREFIX = "/api/v1"
public_api = APIRouter(prefix=API_PREFIX)
system_api = APIRouter(prefix=f"{API_PREFIX}/system", dependencies=[Depends(require_session)])


class SystemConfig(Settings, SafetyStatus):
    pass


class SystemStatus(SafetyStatus):
    status: Literal["ok"] = "ok"
    database: Literal["ok"] = "ok"
    migration_version: int


def error_response(status: int, code: str, headers: dict[str, str] | None = None) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content={"error": {"code": code}},
        headers={"Cache-Control": "no-store", **(headers or {})},
    )


def diagnostic_event(level: int, event: str, **fields: object) -> None:
    LOGGER.log(level, "%s", json.dumps({"event": event, **fields}))


@public_api.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@public_api.get("/session")
def create_session(request: Request) -> dict[str, str]:
    return {"token": request.app.state.session_token}


@system_api.get("/info")
def get_info() -> dict[str, str]:
    return {"name": APP_NAME, "version": APP_VERSION}


@system_api.get("/status")
def get_status(request: Request) -> SystemStatus:
    database: Database = request.app.state.database
    return SystemStatus(migration_version=database.migration_version())


@system_api.get("/config")
def get_config(request: Request) -> SystemConfig:
    database: Database = request.app.state.database
    return SystemConfig(**database.get_settings().model_dump())


@system_api.patch("/config")
def patch_config(patch: SettingsPatch, request: Request) -> SystemConfig:
    database: Database = request.app.state.database
    return SystemConfig(**database.update_settings(patch).model_dump())


def create_app(data_dir: Path | None = None, frontend_dist: Path = FRONTEND_DIST) -> FastAPI:
    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        database = Database(validate_data_dir(data_dir) if data_dir is not None else resolve_data_dir())
        try:
            database.initialize()
        except (OSError, sqlite3.Error, RuntimeError) as exc:
            diagnostic_event(logging.ERROR, "database_initialization_failed", error_type=type(exc).__name__)
            raise
        application.state.database = database
        application.state.session_token = secrets.token_urlsafe(32)
        diagnostic_event(logging.INFO, "app_started", database="ok", migration_version=database.migration_version())
        repository = MarketRepository(database)
        application.state.market_repository = repository
        application.state.replay_store = ReplayStore()
        collector = MarketCollector(repository) if os.environ.get("ALBT_MARKET_DATA") == "1" else None
        application.state.market_collector = collector
        task = asyncio.create_task(collector.run()) if collector is not None else None
        try:
            yield
        finally:
            if task is not None:
                task.cancel()
                with suppress(asyncio.CancelledError):
                    await task

    application = FastAPI(
        title=APP_NAME,
        version=APP_VERSION,
        lifespan=lifespan,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        redirect_slashes=False,
    )

    @application.middleware("http")
    async def local_access(request: Request, call_next: RequestResponseEndpoint) -> Response:
        if not is_local_request(request):
            return error_response(403, "local_access_denied")

        try:
            response = await call_next(request)
        except Exception as exc:
            # Error logs intentionally exclude untrusted request fields and exception messages.
            diagnostic_event(logging.ERROR, "unexpected_request_error", error_type=type(exc).__name__)
            response = error_response(500, "internal_error")

        if request.url.path == "/api" or request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response

    @application.exception_handler(StarletteHTTPException)
    async def handle_http_error(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        code = {
            401: "session_required",
            404: "not_found",
            405: "method_not_allowed",
            422: "invalid_request",
            503: "frontend_unavailable",
        }.get(exc.status_code, "request_failed")
        return error_response(exc.status_code, code, exc.headers)

    @application.exception_handler(RequestValidationError)
    async def handle_validation_error(_: Request, __: RequestValidationError) -> JSONResponse:
        return error_response(422, "invalid_request")

    @application.exception_handler(sqlite3.Error)
    async def handle_database_error(_: Request, exc: sqlite3.Error) -> JSONResponse:
        diagnostic_event(logging.ERROR, "database_unavailable", error_type=type(exc).__name__)
        return error_response(503, "database_unavailable")

    application.include_router(public_api)
    application.include_router(system_api)
    application.include_router(market_api)
    application.include_router(replay_api)
    application.include_router(structure_api)
    application.include_router(rule_comparison_api)
    application.include_router(backtest_api)
    dist = frontend_dist.resolve()

    @application.api_route("/{resource:path}", methods=["GET", "HEAD"], include_in_schema=False)
    def serve_frontend(resource: str) -> FileResponse:
        namespace = resource.partition("/")[0]
        if namespace in {"api", "ws"}:
            raise HTTPException(404, "not_found")

        candidate = (dist / resource).resolve()
        if not candidate.is_relative_to(dist):
            raise HTTPException(404, "not_found")
        if candidate.is_file():
            return FileResponse(candidate)
        if namespace in {"assets", "brand"}:
            raise HTTPException(404, "not_found")

        index = dist / "index.html"
        if not index.is_file():
            raise HTTPException(503, "frontend_unavailable")
        return FileResponse(index, headers={"Cache-Control": "no-cache"})

    return application


app = create_app()

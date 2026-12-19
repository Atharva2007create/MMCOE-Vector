import json
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.api.chat import router as chat_router
from app.api.status import router, v1_router
from app.chat.service import ChatService
from app.core.settings import Settings
from app.db.session import create_database_engine
from app.knowledge.execution import request_window
from app.knowledge.retrieval import KnowledgeService

logger = logging.getLogger("mmcoe")


def error(status: int, code: str, message: str, headers=None) -> JSONResponse:
    return JSONResponse(
        status_code=status, content={"error": {"code": code, "message": message}}, headers=headers
    )


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        logger.setLevel(settings.log_level)
        handler = None
        if not logger.hasHandlers():
            handler = logging.StreamHandler()
            logger.addHandler(handler)
        application.state.engine = create_database_engine(settings)
        application.state.knowledge = (
            KnowledgeService(application.state.engine)
            if application.state.engine is not None
            else None
        )
        # The admissions audience includes minors. Cloud generation is evaluation-only.
        application.state.chat = ChatService(application.state.knowledge, settings)
        logger.info(json.dumps({"event": "application_started", "environment": settings.app_env}))
        try:
            yield
        finally:
            if application.state.engine is not None:
                application.state.engine.dispose()
            logger.info(json.dumps({"event": "application_stopped"}))
            if handler is not None:
                logger.removeHandler(handler)
                handler.close()

    local = settings.app_env != "production"
    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        lifespan=lifespan,
        docs_url="/docs" if local else None,
        redoc_url=None,
        openapi_url="/openapi.json" if local else None,
    )
    application.state.settings = settings

    async def http_error(_request: Request, exc: HTTPException) -> JSONResponse:
        return error(exc.status_code, f"http_{exc.status_code}", "Request failed", exc.headers)

    async def validation_error(_request: Request, _exc: RequestValidationError) -> JSONResponse:
        return error(422, "invalid_request", "Invalid request")

    async def safe_errors(request: Request, call_next):
        try:
            with request_window():
                response = await call_next(request)
        except Exception:
            logger.error(json.dumps({"event": "unhandled_request_error"}))
            response = error(500, "internal_error", "Internal server error")
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Cache-Control"] = "no-store"
        return response

    application.add_exception_handler(HTTPException, http_error)
    application.add_exception_handler(RequestValidationError, validation_error)
    application.middleware("http")(safe_errors)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.origins,
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["Accept", "Authorization", "Content-Type"],
        expose_headers=["Retry-After"],
    )
    application.include_router(router)
    application.include_router(v1_router)
    application.include_router(chat_router)
    return application


app = create_app()

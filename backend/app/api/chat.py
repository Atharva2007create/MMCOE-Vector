import re
from uuid import UUID

from fastapi import APIRouter, Header, HTTPException, Request, Response
from pydantic import ValidationError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from starlette.concurrency import run_in_threadpool

from app.chat.contracts import Answer, LanguagePreference, Message, Session, StatusResponse
from app.chat.sessions import SessionStore

router = APIRouter(prefix="/api/v1/chat", tags=["chat"])


def store(request):
    if request.app.state.engine is None:
        raise HTTPException(503)
    return SessionStore(request.app.state.engine, request.app.state.settings)


def ownership(authorization):
    match = re.fullmatch(r"Bearer ([A-Za-z0-9_-]{43})", authorization or "", flags=re.I)
    if not match:
        raise HTTPException(401, headers={"WWW-Authenticate": "Bearer"})
    return match[1]


def run(request, operation, *args, **kwargs):
    storage = store(request)
    try:
        storage.rate(request.client.host if request.client else "unknown")
        return getattr(storage, operation)(*args, **kwargs)
    except SQLAlchemyError:
        raise HTTPException(503) from None


@router.get("/status", response_model=StatusResponse)
def status(request: Request):
    available = False
    try:
        with store(request).engine.connect() as conn:
            available = bool(
                conn.scalar(
                    text("""SELECT to_regclass('chat_conversation') IS NOT NULL
                    AND to_regclass('chat_request') IS NOT NULL""")
                )
            )
    except (SQLAlchemyError, HTTPException):
        pass
    settings = request.app.state.settings
    generation = (
        "provider_ineligible"
        if settings.llm_provider == "gemini"
        else "local_configured"
        if request.app.state.chat.provider
        else "deterministic"
    )
    return StatusResponse(available=available, generation=generation)


@router.post("/conversations", response_model=Session, status_code=201)
def create(request: Request):
    return run(request, "create")


@router.post(
    "/conversations/{identifier}/messages",
    response_model=Answer,
    responses={
        409: {"description": "Request identifier already used with a different payload."},
        410: {"description": "Request completed, but its reply is unavailable for replay."},
    },
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {"application/json": {"schema": Message.model_json_schema()}},
        },
    },
)
async def send(identifier: UUID, request: Request, authorization: str | None = Header(None)):
    token = ownership(authorization)
    if request.headers.get("content-type", "").split(";", 1)[0].strip() != "application/json":
        raise HTTPException(415)
    payload = bytearray()
    async for chunk in request.stream():
        if len(payload) + len(chunk) > 8192:
            raise HTTPException(413)
        payload.extend(chunk)
    try:
        message = Message.model_validate_json(payload)
    except ValidationError:
        raise HTTPException(422) from None
    return await run_in_threadpool(
        run, request, "send", identifier, token, message, request.app.state.chat
    )


@router.get("/conversations/{identifier}/messages", response_model=list[Answer])
def history(identifier: UUID, request: Request, authorization: str | None = Header(None)):
    return run(request, "history", identifier, ownership(authorization))


@router.get("/conversations/{identifier}/language", response_model=LanguagePreference)
def get_language(identifier: UUID, request: Request, authorization: str | None = Header(None)):
    return run(request, "preference", identifier, ownership(authorization))


@router.put("/conversations/{identifier}/language", response_model=LanguagePreference)
def set_language(
    identifier: UUID,
    preference: LanguagePreference,
    request: Request,
    authorization: str | None = Header(None),
):
    return run(request, "preference", identifier, ownership(authorization), preference)


@router.delete("/conversations/{identifier}/context", status_code=204)
def clear(identifier: UUID, request: Request, authorization: str | None = Header(None)):
    run(request, "clear", identifier, ownership(authorization))
    return Response(status_code=204)


@router.delete("/conversations/{identifier}", status_code=204)
def delete(identifier: UUID, request: Request, authorization: str | None = Header(None)):
    run(request, "clear", identifier, ownership(authorization), delete=True)
    return Response(status_code=204)

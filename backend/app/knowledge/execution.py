"""Bounded PostgreSQL reads with request-scoped timing and safe failure classification."""

import json
import logging
from contextlib import contextmanager
from contextvars import ContextVar
from time import monotonic
from uuid import uuid4

from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, OperationalError, SQLAlchemyError
from sqlalchemy.exc import TimeoutError as PoolTimeout

from app.db.session import CONNECT_TIMEOUT_SECONDS, STATEMENT_TIMEOUT_MS

REQUEST_BUDGET_SECONDS = 48
RETRIEVAL_BUDGET_SECONDS = 16
LOCK_TIMEOUT_MS = 1000
LOGGER = logging.getLogger("mmcoe.retrieval")
_request = ContextVar("retrieval_request", default=None)
_chat_connection = ContextVar("retrieval_chat_connection", default=None)


@contextmanager
def request_window():
    token = _request.set((uuid4().hex, monotonic() + REQUEST_BUDGET_SECONDS))
    try:
        yield
    finally:
        _request.reset(token)


@contextmanager
def borrow_chat_connection(connection):
    token = _chat_connection.set(connection)
    try:
        yield
    finally:
        _chat_connection.reset(token)


class RetrievalDeadline(Exception):
    pass


def remaining_seconds(deadline):
    remaining = deadline - monotonic()
    if remaining <= 0:
        raise RetrievalDeadline
    return remaining


class ReadConnection:
    def __init__(self, connection, deadline, queries):
        self.connection = connection
        self.deadline = deadline
        self.queries = queries
        self.candidate_count = None
        self.statement_limit = STATEMENT_TIMEOUT_MS

    def execute(self, statement, params):
        remaining_ms = max(1, int(remaining_seconds(self.deadline) * 1000))
        if remaining_ms < self.statement_limit:
            self.connection.execute(
                text("SELECT set_config('statement_timeout', :limit, true)"),
                {"limit": str(remaining_ms)},
            )
            self.statement_limit = remaining_ms
        started = monotonic()
        try:
            result = self.connection.execute(statement, params)
        finally:
            self.queries.append(round((monotonic() - started) * 1000, 2))
        return result

    def scalars(self, statement, params):
        return self.execute(statement, params).scalars()


def classify_failure(exc, acquiring):
    original = getattr(exc, "orig", None)
    sqlstate = getattr(original, "sqlstate", None)
    primary = getattr(getattr(original, "diag", None), "message_primary", "") or ""
    if isinstance(exc, RetrievalDeadline):
        return "retrieval_deadline", sqlstate
    if isinstance(exc, PoolTimeout):
        return "pool_timeout", sqlstate
    if sqlstate == "57014":
        category = "statement_timeout" if "statement timeout" in primary else "query_cancelled"
        return category, sqlstate
    if sqlstate == "55P03":
        return "lock_unavailable", sqlstate
    if (
        isinstance(exc, DBAPIError)
        and exc.connection_invalidated
        or sqlstate
        and sqlstate.startswith("08")
        or acquiring
        and isinstance(exc, OperationalError)
        and sqlstate is None
    ):
        return "connection_failure", sqlstate
    if isinstance(exc, SQLAlchemyError):
        return "database_error", sqlstate
    return "retrieval_runtime_error", sqlstate


@contextmanager
def read_connection(engine, borrowed):
    if borrowed is None:
        with engine.connect() as connection:
            yield connection
    else:
        # Rolling back this read-only savepoint also clears local timeout overrides.
        with borrowed.begin_nested() as savepoint:
            yield borrowed
            savepoint.rollback()


def execute_read(engine, method, operation, unavailable):
    started = monotonic()
    window = _request.get()
    request_id, request_deadline = window or (uuid4().hex, started + REQUEST_BUDGET_SECONDS)
    deadline = min(request_deadline, started + RETRIEVAL_BUDGET_SECONDS)
    borrowed = _chat_connection.get()
    if borrowed is not None and borrowed.engine is not engine:
        borrowed = None
    attempts = []
    result = unavailable
    candidate_count = None
    for index in range(2):
        acquisition_started = monotonic()
        attempt = {"queries_ms": []}
        attempts.append(attempt)
        read = None
        try:
            remaining_seconds(deadline)
            with read_connection(engine, borrowed) as connection:
                attempt["acquisition_ms"] = round((monotonic() - acquisition_started) * 1000, 2)
                read = ReadConnection(connection, deadline, attempt["queries_ms"])
                read.execute(
                    text("SELECT set_config('lock_timeout', :limit, true)"),
                    {"limit": str(LOCK_TIMEOUT_MS)},
                )
                result = operation(read)
                candidate_count = read.candidate_count
                remaining_seconds(deadline)
            break
        except (
            SQLAlchemyError,
            RetrievalDeadline,
            OSError,
            ValueError,
            ImportError,
            RuntimeError,
        ) as exc:
            category, sqlstate = classify_failure(exc, "acquisition_ms" not in attempt)
            if (
                category == "statement_timeout"
                and read is not None
                and read.statement_limit < STATEMENT_TIMEOUT_MS
            ):
                category = "retrieval_deadline"
            attempt.setdefault(
                "acquisition_ms", round((monotonic() - acquisition_started) * 1000, 2)
            )
            attempt.update(category=category, sqlstate=sqlstate)
            result = unavailable
            candidate_count = None
            if borrowed is not None and (borrowed.invalidated or category == "connection_failure"):
                # The chat transaction cannot be committed after losing its connection.
                log_read(request_id, method, started, attempts, result, None)
                raise
            if (
                index
                or borrowed is not None
                or category != "connection_failure"
                or deadline - monotonic() <= CONNECT_TIMEOUT_SECONDS
            ):
                break
    log_read(request_id, method, started, attempts, result, candidate_count)
    return result


def log_read(request_id, method, started, attempts, result, candidate_count):
    LOGGER.info(
        "%s",
        json.dumps(
            {
                "event": "retrieval_execution",
                "request_id": request_id,
                "method": method,
                "duration_ms": round((monotonic() - started) * 1000, 2),
                "candidate_count": len(result.results)
                if candidate_count is None
                else candidate_count,
                "result_count": len(result.results),
                "retry_count": len(attempts) - 1,
                "status": result.availability,
                "attempts": attempts,
            }
        ),
    )

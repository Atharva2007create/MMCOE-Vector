import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import text

from app.knowledge.execution import borrow_chat_connection

from .contracts import Answer, Context, LanguagePreference, Session
from .published_guidance import PROFILE_FIELD
from .query import parsed


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def payload_mac(message, token):
    payload = message.model_dump_json(exclude={"request_id"}).encode()
    return hmac.new(token.encode(), payload, hashlib.sha256).hexdigest()


class SessionStore:
    def __init__(self, engine, settings):
        self.engine = engine
        self.settings = settings

    def rate(self, peer):
        now = datetime.now(UTC).replace(second=0, microsecond=0)
        with self.engine.begin() as conn:
            conn.execute(text("DELETE FROM chat_rate WHERE expires_at <= now()"))
            count = conn.scalar(
                text("""INSERT INTO chat_rate(bucket, expires_at, requests)
                VALUES (:bucket, :expires, 1) ON CONFLICT(bucket) DO UPDATE
                SET requests=chat_rate.requests + 1 RETURNING requests"""),
                {
                    "bucket": digest(f"{now.isoformat()}:{peer}"),
                    "expires": now + timedelta(minutes=1),
                },
            )
        if count > self.settings.chat_requests_per_minute:
            raise HTTPException(429, headers={"Retry-After": "60"})

    def create(self):
        identifier, secret = uuid4(), secrets.token_urlsafe(32)
        expires = datetime.now(UTC) + timedelta(hours=self.settings.chat_retention_hours)
        with self.engine.begin() as conn:
            conn.execute(text("DELETE FROM chat_conversation WHERE expires_at <= now()"))
            conn.execute(
                text(
                    "INSERT INTO chat_conversation(id, owner_hash, expires_at) VALUES (:id, :token, :expires)"
                ),
                {"id": identifier, "token": digest(secret), "expires": expires},
            )
        return Session(conversation_id=identifier, token=secret, expires_at=expires)

    def owned(self, conn, identifier, token):
        row = conn.execute(
            text("""SELECT owner_hash, context FROM chat_conversation
            WHERE id=:id AND expires_at > now() FOR UPDATE"""),
            {"id": identifier},
        ).first()
        if not row or not hmac.compare_digest(row.owner_hash, digest(token)):
            raise HTTPException(404)
        return Context.model_validate(row.context)

    def send(self, identifier, token, message, service):
        with self.engine.begin() as conn:
            context = self.owned(conn, identifier, token)
            request = None
            if message.request_id is not None:
                request = {
                    "conversation": identifier,
                    "request": message.request_id,
                    "mac": payload_mac(message, token),
                }
                previous = conn.execute(
                    text("""SELECT r.payload_mac, m.response FROM chat_request r
                    LEFT JOIN chat_message m ON m.id = r.response_id
                        AND m.conversation_id = r.conversation_id
                    WHERE r.conversation_id = :conversation AND r.request_id = :request"""),
                    request,
                ).first()
                if previous is not None:
                    if not hmac.compare_digest(previous.payload_mac, request["mac"]):
                        raise HTTPException(409)
                    if previous.response is None:
                        raise HTTPException(410)
                    return Answer.model_validate(previous.response)
            with borrow_chat_connection(conn):
                answer, updated = service.answer(
                    message.message,
                    context,
                    identifier,
                    message.language,
                    message.response_language,
                    message.response_script,
                )
            if request is not None and answer.status == "service_unavailable":
                # A failed retrieval can be retried without committing context or a result.
                return answer
            conn.execute(
                text("UPDATE chat_conversation SET context=CAST(:context AS jsonb) WHERE id=:id"),
                {"id": identifier, "context": updated.model_dump_json(exclude_none=True)},
            )
            fields = parsed(message.message)
            sensitive = {
                "merit",
                "measure",
                "income",
                "budget",
                "category",
                "seat",
                "domicile",
                "qualification",
                "candidature",
            }
            retain_answer = (
                not sensitive & fields.keys()
                and not PROFILE_FIELD.search(message.message)
                and "Q47" not in answer.intents
                and answer.status
                not in {"out_of_scope", "clarification_required", "service_unavailable"}
            )
            if retain_answer:
                conn.execute(
                    text("""INSERT INTO chat_message(id, conversation_id, created_at, response)
                    VALUES (:message_id, :id, :time, CAST(:response AS jsonb))"""),
                    {
                        "message_id": answer.message_id,
                        "id": identifier,
                        "time": answer.timestamp,
                        "response": answer.model_dump_json(),
                    },
                )
                conn.execute(
                    text("""DELETE FROM chat_message WHERE conversation_id=:id AND id IN (
                    SELECT id FROM chat_message WHERE conversation_id=:id ORDER BY created_at DESC, id DESC OFFSET :keep)"""),
                    {"id": identifier, "keep": self.settings.chat_history_limit},
                )
            if request is not None:
                conn.execute(
                    text("""INSERT INTO chat_request (conversation_id, request_id, payload_mac, response_id)
                    VALUES (:conversation, :request, :mac, :response)"""),
                    {**request, "response": answer.message_id if retain_answer else None},
                )
            return answer

    def preference(self, identifier, token, update=None):
        with self.engine.begin() as conn:
            context = self.owned(conn, identifier, token)
            if update is None:
                return LanguagePreference(
                    language=context.language_preference, script=context.script_preference
                )
            updated = context.model_copy(
                update={
                    "language_preference": update.language,
                    "script_preference": update.script,
                    "established_language": None,
                }
            )
            conn.execute(
                text("UPDATE chat_conversation SET context=CAST(:context AS jsonb) WHERE id=:id"),
                {"id": identifier, "context": updated.model_dump_json(exclude_none=True)},
            )
            return update

    def history(self, identifier, token):
        with self.engine.begin() as conn:
            self.owned(conn, identifier, token)
            rows = conn.scalars(
                text(
                    "SELECT response FROM chat_message WHERE conversation_id=:id ORDER BY created_at, id"
                ),
                {"id": identifier},
            )
            return [Answer.model_validate(row) for row in rows]

    def clear(self, identifier, token, *, delete=False):
        with self.engine.begin() as conn:
            self.owned(conn, identifier, token)
            if delete:
                conn.execute(text("DELETE FROM chat_conversation WHERE id=:id"), {"id": identifier})
            else:
                conn.execute(
                    text("UPDATE chat_conversation SET context='{}'::jsonb WHERE id=:id"),
                    {"id": identifier},
                )
                conn.execute(
                    text("DELETE FROM chat_message WHERE conversation_id=:id"), {"id": identifier}
                )

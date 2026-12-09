import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import text

from .contracts import Answer, Context, LanguagePreference, Session
from .published_guidance import PROFILE_FIELD
from .query import parsed


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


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
            answer, updated = service.answer(
                message.message,
                context,
                identifier,
                message.language,
                message.response_language,
                message.response_script,
            )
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
            if (
                not sensitive & fields.keys()
                and not PROFILE_FIELD.search(message.message)
                and "Q47" not in answer.intents
                and answer.status
                not in {"out_of_scope", "clarification_required", "service_unavailable"}
            ):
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

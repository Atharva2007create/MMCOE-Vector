"""Add anonymous chat persistence."""

from alembic import op

revision = "0003_chat"
down_revision = "0002_knowledge"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""CREATE TABLE chat_conversation (
        id uuid PRIMARY KEY, owner_hash char(64) NOT NULL, expires_at timestamptz NOT NULL,
        context jsonb NOT NULL DEFAULT '{}'::jsonb
    )""")
    op.execute("CREATE INDEX chat_conversation_expiry ON chat_conversation(expires_at)")
    op.execute("""CREATE TABLE chat_message (
        id uuid PRIMARY KEY, conversation_id uuid NOT NULL REFERENCES chat_conversation(id) ON DELETE CASCADE,
        created_at timestamptz NOT NULL, response jsonb NOT NULL
    )""")
    op.execute("CREATE INDEX chat_message_history ON chat_message(conversation_id, created_at, id)")
    op.execute("""CREATE TABLE chat_rate (
        bucket char(64) PRIMARY KEY, expires_at timestamptz NOT NULL, requests int NOT NULL CHECK (requests > 0)
    )""")
    op.execute("CREATE INDEX chat_rate_expiry ON chat_rate(expires_at)")


def downgrade():
    op.execute("DROP TABLE chat_rate")
    op.execute("DROP TABLE chat_message")
    op.execute("DROP TABLE chat_conversation")

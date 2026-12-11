"""Track completed chat requests without extending answer retention."""

from alembic import op

revision = "0004_chat_requests"
down_revision = "0003_chat"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""CREATE TABLE chat_request (
        conversation_id uuid NOT NULL REFERENCES chat_conversation(id) ON DELETE CASCADE,
        request_id uuid NOT NULL,
        payload_mac char(64) NOT NULL,
        response_id uuid,
        PRIMARY KEY (conversation_id, request_id)
    )""")


def downgrade():
    op.execute("DROP TABLE chat_request")

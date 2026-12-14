"""Add reviewed documentary claims without rewriting admission facts or vectors."""

from alembic import op

revision = "0005_documentary_facts"
down_revision = "0004_chat_requests"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""CREATE TABLE kb_documentary_fact (
        id text PRIMARY KEY,
        evidence_id text NOT NULL REFERENCES kb_evidence(id),
        subject text NOT NULL,
        relationship text NOT NULL,
        statement text NOT NULL,
        programme text,
        department text,
        academic_year text,
        conditions text[] NOT NULL DEFAULT '{}',
        exceptions text[] NOT NULL DEFAULT '{}',
        span_start integer NOT NULL CHECK (span_start >= 0),
        span_end integer NOT NULL CHECK (span_end > span_start),
        status text NOT NULL CHECK (status IN ('PENDING', 'VERIFIED', 'REJECTED')),
        disclosure_eligible boolean NOT NULL DEFAULT false,
        review_basis text,
        CHECK (status <> 'VERIFIED' OR (disclosure_eligible AND review_basis IS NOT NULL)),
        UNIQUE(evidence_id, relationship, span_start, span_end)
    )""")
    op.execute("""CREATE INDEX kb_documentary_fact_verified_relation
        ON kb_documentary_fact(relationship) WHERE status='VERIFIED' AND disclosure_eligible""")


def downgrade():
    op.execute("DROP TABLE kb_documentary_fact")

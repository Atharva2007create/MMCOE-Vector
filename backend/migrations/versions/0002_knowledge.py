"""Add the Phase 2 evidence, structured facts and retrieval index."""

from alembic import op

revision = "0002_knowledge"
down_revision = "0001_vector"
branch_labels = None
depends_on = None


def upgrade():
    for statement in (
        """CREATE TABLE kb_source (
            id text PRIMARY KEY, name text NOT NULL, url text NOT NULL
        )""",
        """CREATE TABLE kb_resource (
            id text PRIMARY KEY, source_id text NOT NULL REFERENCES kb_source,
            url text NOT NULL, status text NOT NULL, UNIQUE (source_id, url)
        )""",
        """CREATE TABLE kb_document (
            id text PRIMARY KEY, canonical_hash text NOT NULL,
            academic_year text CHECK (academic_year ~ '^[0-9]{4}-[0-9]{2}$'),
            kind text NOT NULL
        )""",
        """CREATE TABLE kb_version (
            id text PRIMARY KEY, resource_id text NOT NULL REFERENCES kb_resource,
            document_id text NOT NULL REFERENCES kb_document,
            previous_id text REFERENCES kb_version, artifact_id text NOT NULL,
            extracted_hash text NOT NULL, extracted_path text NOT NULL, raw_path text,
            final_url text NOT NULL, title text NOT NULL, language text,
            academic_year text, examination_year smallint, published_on date,
            effective_on date, retrieved_at timestamptz NOT NULL,
            active boolean NOT NULL, review_status text NOT NULL,
            UNIQUE (resource_id, artifact_id)
        )""",
        """CREATE UNIQUE INDEX kb_version_active ON kb_version(resource_id) WHERE active""",
        """CREATE TABLE kb_domain (id text PRIMARY KEY, name text NOT NULL)""",
        """CREATE TABLE kb_category (
            id text PRIMARY KEY, domain_id text NOT NULL REFERENCES kb_domain, name text NOT NULL
        )""",
        """CREATE TABLE kb_issue (
            id text PRIMARY KEY, kind text NOT NULL CHECK (kind IN ('gap', 'discrepancy', 'review')),
            details jsonb NOT NULL
        )""",
        """CREATE TABLE kb_run (
            id text PRIMARY KEY, processing_version text NOT NULL, corpus_hash text NOT NULL,
            started_at timestamptz NOT NULL DEFAULT now(), finished_at timestamptz,
            details jsonb NOT NULL
        )""",
        """CREATE TABLE kb_chunk (
            id text PRIMARY KEY, document_id text NOT NULL REFERENCES kb_document,
            content_hash text NOT NULL, body text NOT NULL CHECK (length(body) > 0),
            search_text text NOT NULL, processing_version text NOT NULL,
            active boolean NOT NULL,
            tokens integer NOT NULL CHECK (tokens BETWEEN 1 AND 512),
            search_vector tsvector GENERATED ALWAYS AS
                (to_tsvector('simple'::regconfig, search_text)) STORED
        )""",
        """CREATE INDEX kb_chunk_fts ON kb_chunk USING gin(search_vector) WHERE active""",
        """CREATE TABLE kb_chunk_category (
            chunk_id text NOT NULL REFERENCES kb_chunk, category_id text NOT NULL REFERENCES kb_category,
            PRIMARY KEY (chunk_id, category_id)
        )""",
        """CREATE TABLE kb_evidence (
            id text PRIMARY KEY, version_id text NOT NULL REFERENCES kb_version,
            chunk_id text REFERENCES kb_chunk, page integer CHECK (page >= 1),
            section text, table_no integer CHECK (table_no >= 1),
            row_no integer CHECK (row_no >= 1), active boolean NOT NULL
        )""",
        """CREATE INDEX kb_evidence_chunk ON kb_evidence(chunk_id) WHERE active""",
        """CREATE TABLE kb_embedding (
            chunk_id text NOT NULL REFERENCES kb_chunk, model_id text NOT NULL,
            embedding vector(384) NOT NULL, PRIMARY KEY (chunk_id, model_id)
        )""",
        """CREATE INDEX kb_embedding_cosine ON kb_embedding USING hnsw (embedding vector_cosine_ops)""",
        """CREATE TABLE kb_fact (
            id text PRIMARY KEY, logical_id text NOT NULL, evidence_id text NOT NULL REFERENCES kb_evidence,
            kind text NOT NULL, programme text, branch text, academic_year text,
            route text, round text, seat_category text, quota text, fee_type text,
            scheme text, exam text, institute_code text, choice_code text,
            amount numeric CHECK (amount >= 0), unit text, event_date date,
            status text NOT NULL CHECK (status IN ('VERIFIED', 'PARTIALLY_VERIFIED',
                'UNVERIFIED', 'CONFLICTING', 'SUPERSEDED', 'NOT_AVAILABLE')),
            active boolean NOT NULL, details jsonb NOT NULL,
            CHECK (amount IS NULL OR unit IS NOT NULL),
            CHECK (unit IS DISTINCT FROM 'PERCENTILE' OR amount BETWEEN 0 AND 100)
        )""",
        """CREATE INDEX kb_fact_filters ON kb_fact(kind, academic_year, programme) WHERE active""",
        """CREATE INDEX kb_fact_identifiers ON kb_fact(choice_code, institute_code) WHERE active""",
    ):
        op.execute(statement)


def downgrade():
    for table in (
        "fact",
        "embedding",
        "evidence",
        "chunk_category",
        "chunk",
        "run",
        "issue",
        "category",
        "domain",
        "version",
        "document",
        "resource",
        "source",
    ):
        op.execute(f"DROP TABLE kb_{table}")

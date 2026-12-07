# System architecture

## Phase 0

One repository holds the Next.js frontend, FastAPI backend, Docker Compose environment, PostgreSQL with pgvector, configuration and tests. The browser calls the public liveness endpoint. The backend exposes separate liveness and database readiness. Readiness requires a usable connection, the Alembic foundation revision and a working pgvector operation.

Compose routes backend database traffic over the internal network and binds web services to loopback. OpenAPI is available in local development. Configure secrets through environment variables. Production database connections require certificate and hostname validation. Development and production deployment configurations are separate.

## Subsequent phases

1. Collect permitted public official evidence. Maintain original versions, hashes, academic year, publisher, timestamps and extraction quality.
2. Validate and structure critical fields. Use PostgreSQL relational records for exact numbers, pgvector for semantic retrieval and PostgreSQL full-text search for keyword retrieval. Preserve links between document versions, chunks and verified records.
3. Implement backend chat: query → language and intent analysis → relevant authority/year selection → structured SQL and hybrid retrieval → grounded model reasoning → answer validation → cited response. Deterministic rules handle sensitive arithmetic, dates and numerical comparisons. Missing, stale and conflicting evidence require explicit handling.
4. Evaluate shared-corpus multilingual retrieval and generation, reviewed localisation dictionaries, explicit preference precedence, factual parity and session context across English, Hindi and Marathi.
5. Build the approved responsive UI and accepted states with accessibility verification.
6. Integrate the actual frontend and backend including cancellation, retry and session isolation.
7. Validate retrieval, claim-level evidence, multilingual parity, security, accessibility, visual states and load using source-verified evaluation.
8. Evaluate deployment options, operations, backups, privacy and monitoring. Vercel, Render, Supabase and object storage remain candidates.

The future data model covers sources, documents and versions, chunks and embeddings, programmes, seat matrices and cutoffs, fee and scholarship evidence, rules and deadlines, placements, contacts, temporary sessions, updates and extraction logs. Concrete fields, indexing and vector dimensions follow validation. Source artefacts go in controlled storage and query-critical structured and vector data in PostgreSQL.

Future security work includes rate limiting, prompt-injection defences, checked source allowlists, session isolation, request limits, retention, attachment controls if approved, applicant privacy and AI usage monitoring. Hosting, sessions, uploads and use of institutional brand assets require the applicable decisions before launch.

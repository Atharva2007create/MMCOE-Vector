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

Phase 2 adds local corpus preparation, PostgreSQL source and evidence records, structured facts, full-text search and 384-dimensional pgvector storage. Original artifacts and the embedding cache stay outside Git. The [Phase 2 report](../phases/PHASE_2_REPORT.md) covers schema relationships, retrieval contracts, processing and verification.

Phase 3 adds anonymous PostgreSQL chat sessions and an evidence-grounded backend. The query and session layer calls the existing retrieval service, validates applicability and constructs citations. The backend owns factual rendering and uses provider output only to order approved evidence. See the [Phase 3 report](../phases/PHASE_3_REPORT.md).

Phase 4 adds script and language detection before query analysis. A domain alias registry normalises recognized terms and Unicode digits. Structured and hybrid searches still use the same PostgreSQL knowledge base. The answer renderer applies localised templates to the same evidence blocks and typed values, with the original official citations retained. The optional local provider copies prevalidated descriptive text, bound to its citation. Session language preferences live in the existing protected conversation JSON, without a schema migration. See the [Phase 4 report](../phases/PHASE_4_REPORT.md).

Future security work includes rate limiting, prompt-injection defences, checked source allowlists, session isolation, request limits, retention, attachment controls if approved, applicant privacy and AI usage monitoring. Hosting, sessions, uploads and use of institutional brand assets require the applicable decisions before launch.

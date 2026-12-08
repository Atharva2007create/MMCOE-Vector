# Phase 0 architecture decision records

| Decision | Status | Rationale |
| --- | --- | --- |
| ADR-001 Monorepo | Accepted | One CI and version history with clear frontend, API, infrastructure, data and docs boundaries. |
| ADR-002 Next.js and FastAPI | Accepted | Typed web UI and API, responsive shell and a Python foundation for future retrieval and processing. |
| ADR-003 PostgreSQL with pgvector | Accepted | One database supports authoritative structured data, text search and vector operations. |
| ADR-004 Compose development | Accepted | Containers provide consistent runtimes and persistent, private database networking. |
| ADR-005 Environment settings | Accepted | Separate frontend public configuration and backend secrets. Credentials are optional for liveness and required for readiness. |
| ADR-006 Structured and unstructured evidence | Accepted direction | Keep original source artefacts and provenance. Validate structured records for exact retrieval and use document passages for textual evidence. |
| ADR-007 AI and embeddings | Deferred | Gemini Flash is a candidate. Multilingual quality, cost, privacy, availability and retrieval needs determine exact models and dimensions. |
| ADR-008 Phase 2 local retrieval embeddings | Selected for Phase 2 | Pinned multilingual E5 small performs CPU inference locally with 384-dimensional normalized vectors. Evaluate on the archived corpus before future model changes. [Model configuration](../phases/PHASE_2_REPORT.md#embeddings-and-retrieval) |

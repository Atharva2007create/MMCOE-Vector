# MMCOE Vector

Independent admissions guidance for prospective MMCOE students and families. MMCOE Vector covers 47 query categories in English, Hindi and Marathi, including Roman and mixed input.

- `frontend/` — Next.js App Router, React, TypeScript, Tailwind, Lucide and Vitest.
- `backend/` — FastAPI, Pydantic Settings, SQLAlchemy, Psycopg, Alembic and Pytest.
- `compose.yaml` — Node 24 LTS, Python 3.14, PostgreSQL 17 and pgvector.
- `config/sources/`, `data/` and `docs/` — authority registry, future data workspace, architecture and acceptance evidence.

The registered authorities are MMCOE, Maharashtra CET Cell, NTA JEE Main, MahaDBT and Maharashtra FRA. See [source rules](docs/specifications/sources.md).

## Local development

Use Git and Docker Desktop with the Linux engine and Compose. On Windows with WSL 2, check engine availability with `docker info`. From the repository root, copy `.env.example` to `.env` (`Copy-Item .env.example .env` in PowerShell or `cp .env.example .env` in a POSIX shell). Set a local PostgreSQL password in `.env`. Keep `.env` local. Compose builds the database URL using its internal hostname and passes no AI credentials.

```sh
docker compose config --quiet
docker compose up --build --wait --wait-timeout 120
docker compose ps
docker compose logs -f frontend backend db
docker compose exec backend alembic upgrade head
docker compose exec backend python -m pytest -m 'not integration'
docker compose exec frontend npm test
docker compose stop
```

Frontend http://localhost:3000, API http://localhost:8000, OpenAPI UI http://localhost:8000/docs. Check `/health`, `/ready` and `/api/v1/status` on the API. Set FRONTEND_PORT or BACKEND_PORT to avoid conflicts and update CORS_ALLOWED_ORIGINS and NEXT_PUBLIC_API_BASE_URL to match. The browser calls the host API URL and the API calls the database over Compose’s network. The DB has no host port mapping by default. To develop against a host-accessible database, add a Compose override binding db port 5432 to `127.0.0.1` at POSTGRES_HOST_PORT and set DATABASE_URL for the host Python process. POSTGRES_PORT is the server port when constructing a URL from individual host settings.

### Host checks

Use Node.js 24 LTS and npm with `npm ci` in frontend. Run `npm run lint`, `npm run format`, `npm run typecheck`, `npm test`, `npm run build` and `npm run dev`. Export NEXT_PUBLIC_API_BASE_URL in the shell or set it in `frontend/.env.local`.

Create a Python virtual environment and activate it. From backend, install with `python -m pip install -r requirements.lock`. Run `python -m ruff check .`, `python -m ruff format --check .`, `python -m pytest -m 'not integration'` and `python -m uvicorn app.main:app --port 8000 --no-access-log`. Set TEST_DATABASE_URL to a **disposable** pgvector-enabled PostgreSQL database for `python -m pytest -m integration`. The integration test applies the initial extension migration. Host processes read exported variables and do not automatically consume the root Compose environment file. The backend can start without PostgreSQL credentials, in which case readiness returns HTTP 503.

With both services running, run `node tests/browser-smoke.mjs` in frontend using installed Chrome. Override SMOKE_BROWSER_CHANNEL, SMOKE_FRONTEND_URL and SMOKE_BACKEND_URL for alternate browser channels or ports.

Phase 0 is complete. The [Phase 0 report](docs/phases/PHASE_0_REPORT.md) records the verified Docker stack, migration, endpoints, browser and CI.

Phase 1 runs separately using the Python environment. See the [collection guide](docs/specifications/collection.md) and [Phase 1 report](docs/phases/PHASE_1_REPORT.md) for the local evidence archive, coverage and gaps.

The [Phase 2 report and execution guide](docs/phases/PHASE_2_REPORT.md) describe the PostgreSQL knowledge base, local model cache, retrieval interface and verification commands. Use `compose.knowledge.yaml` for optional localhost access to the existing development database from the Python CLI.

Phase 3 exposes an admissions chat backend under `/api/v1/chat`. See the [Phase 3 report](docs/phases/PHASE_3_REPORT.md) for requests, source citations, anonymous session ownership and the provider gate. The final interface remains a later phase.

Phase 4 adds English, Hindi and Marathi chat responses, Roman and mixed-language input, and per-conversation language preferences. See the [Phase 4 report](docs/phases/PHASE_4_REPORT.md) for the API, local evaluation commands and known localisation limits.

Phase 5 provides the responsive multilingual frontend. See the [Phase 5 report](docs/phases/PHASE_5_REPORT.md) for the supported interface, verification commands and Phase 6 integration handover.

Phase 6 integrates the live admissions API, anonymous sessions, reply preferences and reliable retries. See the [Phase 6 report](docs/phases/PHASE_6_REPORT.md) for the integration contract, local checks and acceptance status.

Phase 7 evaluates the integrated system against a frozen independent benchmark. The [Phase 7 report](docs/phases/PHASE_7_REPORT.md) records the targeted fixes, remaining quality gates and deployment-readiness decision.

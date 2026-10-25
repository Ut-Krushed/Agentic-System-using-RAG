# Enterprise Agentic RAG System

This repository is being built in working milestones. **Phase 1** supplies a secure development skeleton: FastAPI exposes a health endpoint and the React/Vite client checks it. No AI provider is contacted and no credential is required yet.

## Architecture roadmap

The final system is a bounded LangGraph workflow. A router selects internal retrieval, external current-information search, or direct reasoning. Internal retrieval is permission-filtered in Pinecone before an LLM grades evidence. Unhelpful evidence can trigger a limited query rewrite; a bounded fallback uses Tavily. An answer generator receives only selected evidence, and a provenance validator accepts citations only when they refer to retrieved chunks or returned web results.

```text
Browser → FastAPI → LangGraph router
                   ├─ internal: Pinecone → grader → (rewrite, max 2) → answer
                   ├─ external: Tavily → evidence evaluation → answer
                   └─ direct: answer
                                             ↓
                                  provenance validation → cited response
```

Authorization is enforced at API, document-service, and Pinecone-filter layers; an LLM never decides access. Retrieved documents and web content are untrusted data, never executable instructions.

## Folder map

```text
agentic-rag-system/
├── backend/
│   ├── app/{api,core,schemas}/
│   ├── tests/
│   └── requirements.txt
├── frontend/
│   └── src/services/
├── .env.example
└── README.md
```

Future phases add non-empty modules only when their behavior is implemented: `agents/`, `graph/`, `ingestion/`, `retrieval/`, and `services/` in the backend; then React `components/`, `pages/`, and auth hooks.

## Prerequisites

- Python 3.11+ (this machine has Python 3.12.10)
- Node.js 20+ and npm (this machine has Node 24.18.0)
- Git, Docker Desktop (later phases), and accounts/API keys for OpenAI, Pinecone, and Tavily (from Phase 2)

## Run Phase 1

Terminal 1:

```powershell
cd C:\Users\msi-1\Documents\Codex\2026-10-25\tr\agentic-rag-system
Copy-Item .env.example .env
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r backend\requirements.txt
$env:PYTHONPATH = (Get-Location).Path + "\\backend"
uvicorn app.main:app --app-dir backend --reload --port 8000
```

Expect `GET http://localhost:8000/health` to return `{"status":"ok", ...}`. API documentation is at `http://localhost:8000/docs`.

Terminal 2:

```powershell
cd C:\Users\msi-1\Documents\Codex\2026-10-25\tr\agentic-rag-system\frontend
npm install
npm run dev
```

Open the Vite URL (normally `http://localhost:5173`). It should show `API ok (development)` once the backend is running.

## Verify Phase 1

```powershell
cd C:\Users\msi-1\Documents\Codex\2026-10-25\tr\agentic-rag-system
$env:PYTHONPATH = (Get-Location).Path + "\\backend"
pytest backend\tests -q
```

Expected result: `1 passed`.

## OpenAI note

The brief explicitly requests `gpt-4o`, so the environment template preserves it for later phases. The official model catalog lists GPT-4o and the embedding models; provider code will use the supported SDK API and validated structured outputs when Phase 3 begins. Do not place real keys in `.env.example` or commit `.env`.
## Phase 2: Document ingestion and basic retrieval

The API now accepts `PDF`, UTF-8 `TXT`, and `MD` files through `POST /api/v1/documents/upload`. It calculates a SHA-256 content hash, prevents duplicate ingestion per tenant, extracts text (PyMuPDF for PDFs), chunks it with configured overlap, generates OpenAI embeddings, then upserts vectors to the tenant-specific Pinecone namespace. Each vector records the document, chunk, tenant, scope, page (when known), upload time, version, source type, and chunk text.

Before running this phase, create a Pinecone **serverless dense-vector** index named by `PINECONE_INDEX_NAME`. For `text-embedding-3-small` with its default dimensions, configure the index dimension as `1536` and metric as `cosine`. Put real `OPENAI_API_KEY` and `PINECONE_API_KEY` values only in your ignored `.env` file.

Restart the backend after installing the revised requirements:

```powershell
pip install -r backend\requirements.txt
$env:PYTHONPATH = (Get-Location).Path + "\\backend"
uvicorn app.main:app --app-dir backend --reload --port 8000
```

For local Phase 2 testing only, every protected endpoint requires these development identity headers:

```powershell
$headers = @{ "X-Dev-Tenant-ID" = "acme"; "X-Dev-User-ID" = "student" }
Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/v1/documents/upload -Headers $headers -Form @{ file = Get-Item .\sample-policy.txt }
Invoke-RestMethod -Method Get -Uri "http://localhost:8000/api/v1/documents/search?query=leave%20policy" -Headers $headers
```

The header adapter is not production authentication. It is intentionally blocked outside `ENVIRONMENT=development`; Phase 7 will replace it with login-issued identity and role checks. Retrieval always namespaces and filters by the server-derived tenant context, so one tenant's vectors cannot be returned to another.

## Phase 3: Agentic retrieval workflow

`POST /api/v1/chat` now runs a stateful LangGraph workflow. It begins with a Pydantic-validated route decision:

- `internal` → tenant-filtered retrieval → per-chunk relevance grading.
- Relevant evidence → `evidence_ready` for the answer-generation phase.
- No relevant evidence → query rewrite → repeat retrieval and grading, at most `MAX_RETRIEVAL_RETRIES` times.
- Exhausted retries → an explicit `insufficient_evidence` result.
- `direct` and `external` routes stop safely as pending states; Phase 4 adds the Tavily node and the answer generator follows after that.

The router never sends company-specific questions to external search as a fallback. Router, grader, and rewriter calls use GPT-4o Structured Outputs backed by Pydantic models, so an invalid model response cannot silently choose a graph branch.

Test the graph after installing requirements:

```powershell
$env:PYTHONPATH = (Get-Location).Path + "\\backend"
pytest backend\tests\test_graph_edges.py -q

$headers = @{ "X-Dev-Tenant-ID" = "acme"; "X-Dev-User-ID" = "student" }
Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/v1/chat -Headers $headers -ContentType "application/json" -Body '{"query":"What is our leave policy?"}'
```

Expected internal-path result: `status: "evidence_ready"` with only graded, tenant-filtered chunks in `evidence`. For an absent policy after two rewrites: `status: "insufficient_evidence"`. This endpoint deliberately does not yet generate an answer from evidence; that is the next component, so no unsupported answer is presented.

## Phase 4: Tavily external-search fallback

The graph now executes Tavily search for questions routed as external/current information. It can also use public web search after internal retrieval exhausts its rewrite budget, but only when the router explicitly marks the original query safe for public search. Tenant IDs, document text, metadata, and authentication context are never supplied to Tavily.

Tavily returns title, URL, score, and page content. The application retains only results that include a real title, URL, and page content, then independently evaluates each page against the original question before exposing it as `web_evidence`. Empty searches, provider failures, and rejected pages terminate as `insufficient_evidence`; they do not fabricate a web citation.

Set `TAVILY_API_KEY` in `.env`, then reinstall requirements and restart the backend:

```powershell
pip install -r backend\requirements.txt
uvicorn app.main:app --app-dir backend --reload --port 8000
```

Try a public, current question:

```powershell
$headers = @{ "X-Dev-Tenant-ID" = "acme"; "X-Dev-User-ID" = "student" }
Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/v1/chat -Headers $headers -ContentType "application/json" -Body '{"query":"What are the latest Python release notes?"}'
```

Expected result: `route: "external"`, `status: "evidence_ready"`, and a `web_evidence` array containing actual Tavily URLs. Answer generation and user-visible citation formatting remain Phase 5 work.

## Phase 5: Answer generation and provenance validation

The LangGraph workflow now sends only graded internal chunks or independently evaluated Tavily results to the answer generator. It emits an answer draft containing source IDs, not document names or URLs. The provenance validator builds a trusted source registry from the actual retrieved records and rejects any missing or fabricated source ID. It then creates frontend-ready citations from trusted metadata: internal citations include document ID, name, and page; external citations include the Tavily title and URL.

A response is `answer_ready` only when its citations validate. Otherwise, it becomes an honest `insufficient_evidence` response. Direct reasoning can return an uncited answer only when it has no required external or document evidence. This validates source identity, not every natural-language claim; future evaluations should measure claim-level grounding before making stronger attribution guarantees.

Test the response after restarting the backend:

```powershell
$headers = @{ "X-Dev-Tenant-ID" = "acme"; "X-Dev-User-ID" = "student" }
Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/v1/chat -Headers $headers -ContentType "application/json" -Body '{"query":"What is our leave policy?"}'
```

Expected fields are `answer`, `confidence`, and `citations`. A citation contains only a document/page or URL that the server supplied to the generator; the model cannot create a plausible-but-false source.

## Phase 6: React workspace

The Vite frontend now uses Tailwind CSS with its official Vite plugin. It contains:

- A development-identity screen that sets the temporary local tenant/user headers.
- A chat experience with history, loading/error states, confidence markers, and clickable external citations.
- Document upload progress plus tenant-scoped list, re-index, and delete actions.
- An admin dashboard shell which will populate once the Phase 7 protected metrics endpoint exists.

Start both services in separate terminals:

```powershell
# Terminal 1, repository root
uvicorn app.main:app --app-dir backend --reload --port 8000

# Terminal 2, frontend directory
cd frontend
npm run dev
```

Open the Vite URL (normally `http://localhost:5173`), enter a development tenant and user ID, then upload a document or ask a question. The frontend stores only the temporary development identity in browser local storage. It never stores provider keys and must be replaced by real login/token handling in Phase 7.

If npm encounters a restricted global cache, set a writable cache for the command:

```powershell
$env:npm_config_cache = "C:\\temp\\npm-cache"
npm install
```

## Phase 7: Authentication, authorization, and safeguards

Protected API routes now require an `Authorization: Bearer <JWT>` header. Login checks an Argon2 password hash and issues a short-lived signed JWT containing only the user ID, tenant ID, and roles. The backend derives access context from that validated token, never from tenant headers supplied by the browser.

Before first startup, set a unique `JWT_SECRET_KEY` and bootstrap administrator credentials in the ignored `.env` file:

```env
JWT_SECRET_KEY=generate-a-long-random-secret
BOOTSTRAP_ADMIN_EMAIL=admin@example.com
BOOTSTRAP_ADMIN_PASSWORD=use-a-long-unique-password
BOOTSTRAP_ADMIN_TENANT_ID=acme
```

The administrator is created once at application startup. Administrators may upload, re-index, delete documents, and read metrics. Authenticated employees can query and list documents belonging to their token's tenant. The database lookup and Pinecone namespace/filter enforcement remain server-side, preventing cross-tenant object access.

This phase also adds a per-client in-memory rate limit, request-size enforcement, safer generic error responses, and a protected `GET /api/v1/admin/metrics` endpoint. For multi-instance production deployments, replace the in-memory rate limiter with a shared store such as Redis and add durable audit logs.

Restart after installing the new dependencies:

```powershell
pip install -r backend\requirements.txt
uvicorn app.main:app --app-dir backend --reload --port 8000
```

Then sign in from the React screen using the bootstrap credentials. Do not use the example password in production, and do not commit `.env`.

## Phase 8: Containers, CI, and deployment

Local containers are defined in `docker-compose.yml`. Create `.env` from `.env.example`, set real credentials and a unique JWT secret, then run:

```powershell
docker compose up --build
```

Open `http://localhost:8080`. Nginx serves the React build and proxies API requests to the private FastAPI container. The named `backend-data` volume preserves SQLite metadata and uploaded originals across container recreation. Use a managed relational database and object storage before production; a single-container SQLite volume is not an HA production database.

CI in `.github/workflows/ci.yml` installs backend dependencies, runs pytest, builds the frontend, then verifies that both Docker images build. The workflow does not require provider secrets because unit tests mock external providers.

For DigitalOcean App Platform, connect the repository and use `.do/app.yaml` as the starting app specification. Add `JWT_SECRET_KEY`, `OPENAI_API_KEY`, `PINECONE_API_KEY`, and `TAVILY_API_KEY` as encrypted **runtime** variables in the App Platform console. Do not set them as Docker build arguments or commit them into an app spec. Set `BACKEND_CORS_ORIGINS` to the final frontend HTTPS URL.

Production checklist:

- Enable the platform-managed HTTPS domain and redirect custom domains to HTTPS.
- Use a managed PostgreSQL-compatible database and object storage; back up both data and Pinecone index snapshots.
- Replace the in-memory rate limit with Redis, add audit events, alerting, and log retention.
- Restrict CORS to the exact frontend origin, rotate API/JWT secrets, and use a non-bootstrap identity provider for employees.
- Set CPU/memory limits, health alerts, rollback policy, and separate staging from production.
- Test document deletion, restore procedures, tenant isolation, and rollback before launch.

## Phase 9: Final validation

See `docs/VALIDATION.md` for automated checks, manual user journeys, and known limitations. Completion means running the listed checks in an environment with configured provider credentials and Docker Desktop, then recording the results for your deployment.

## Phase 9: Final validation

See `docs/VALIDATION.md` for automated checks, manual user journeys, and known limitations. Completion means running the listed checks in an environment with configured provider credentials and Docker Desktop, then recording the results for your deployment.

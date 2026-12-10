# Software Factory

**An AI-powered software engineering workspace for teams.**

Software Factory turns engineering work into an orchestrated, observable workflow. Connect a Git repository and coding-agent runtimes, describe a task in natural language, and let the platform execute work in a real Git worktree, stream progress, run tests, collect diffs, and open a GitHub pull request.

It brings project collaboration, coding-agent execution, workflow orchestration, repository knowledge, and engineering governance into one platform.

Software Factory is not intended to be just another chat interface wrapped around a language model. It is an engineering workspace in which AI coding tools become connected execution components. The platform gives those tools a project, repository, task, working branch, execution context, and a review path. This makes it possible to move from an instruction such as *"add an API endpoint and update the tests"* to a traceable engineering run whose output can be inspected.

The central idea is to separate **what needs to be done** from **which coding agent performs the work**. A task describes the desired outcome. The orchestration layer decides which configured runtime is suitable, prepares the workspace, supplies relevant context, monitors execution, and collects the result. This abstraction makes the system extensible: different agent CLIs and local runtimes can participate without changing the task and workflow model.

> **Project status:** The core platform is implemented, with multi-agent orchestration, document RAG, repository knowledge ingestion, notifications, audit visibility, and execution tracing. Some capabilities remain intentionally limited; see [Implementation status](#implementation-status) and [Known limitations](#known-limitations).

## Contents

- [What it does](#what-it-does)
- [Core capabilities](#core-capabilities)
- [Architecture](#architecture)
- [Technology stack](#technology-stack)
- [Getting started](#getting-started)
- [Configuration](#configuration)
- [Local development](#local-development)
- [How execution works](#how-execution-works)
- [Project structure](#project-structure)
- [Testing and verification](#testing-and-verification)
- [Implementation status](#implementation-status)
- [Known limitations](#known-limitations)
- [Engineering documentation](#engineering-documentation)

## What it does

Software Factory is designed around a simple engineering loop:

1. Organize work into organizations and projects.
2. Connect a source-code repository and one or more coding-agent runtimes.
3. Submit a task or define a multi-step workflow.
4. Assign agents explicitly or let capability-based routing select an eligible runtime.
5. Execute against a real Git worktree while progress is streamed to the workspace.
6. Inspect changes, test results, execution attempts, and review context.
7. Push the resulting branch and create a real GitHub pull request when the Git integration is configured.

The platform is built to report actual execution outcomes. A task is not marked successful simply because an agent was invoked; completion depends on the runtime's reported result. Missing credentials, unavailable services, failed tests, and unsuccessful Git operations are surfaced as real failures or unavailable states.

## The problem Software Factory addresses

AI coding assistants are useful, but using several of them in a real software project creates operational problems:

- **Fragmented tools:** developers switch between coding-agent CLIs, terminals, Git clients, issue trackers, and project documentation.
- **No shared execution model:** each agent has its own invocation style, configuration, output format, and limitations.
- **Weak task traceability:** a prompt and an agent response do not necessarily tell a team which files changed, which tests ran, or why a task failed.
- **Limited coordination:** larger engineering tasks need dependencies, parallel work, shared context, and controlled handoffs.
- **Missing project context:** agents need repository structure and relevant technical documentation, not just the latest prompt.
- **Governance requirements:** teams need authentication, project-level permissions, credential handling, audit visibility, and reviewable changes.

Software Factory addresses these problems by placing an orchestration and project-workspace layer around coding-agent runtimes. It does not replace the underlying agents. Instead, it provides a consistent way to configure, invoke, coordinate, observe, and review their work.

## A mental model: the Factory as an engineering control plane

Think of the platform as five cooperating layers:

1. **Workspace layer —** organizations, memberships, projects, repository connections, and permissions define where engineering work belongs.
2. **Task layer —** tasks and workflows describe the requested outcome, dependencies, execution constraints, and expected deliverables.
3. **Orchestration layer —** the Factory Supervisor selects eligible runtimes, schedules independent work, passes context between dependent steps, and handles configured retries or handoffs.
4. **Execution layer —** runtime adapters invoke the selected coding agent against a real Git worktree and branch. The platform captures output and resulting changes.
5. **Knowledge and governance layer —** repository structure, document retrieval, audit records, notifications, and review surfaces help make execution understandable and controllable.

This separation is important. The orchestration layer should not need to know every provider-specific command, and a runtime adapter should not own project permissions or workflow scheduling. Each component has a focused responsibility.

## Example: from a task to a reviewed change

Imagine a developer asks:

> Add pagination to the customers endpoint, update the API documentation, and add tests.

A typical Software Factory run follows this path:

1. The developer creates the task inside a project that is connected to a Git repository.
2. The backend verifies the user's project permissions and checks that the requested runtime is configured and available.
3. The execution service prepares a task-specific branch and Git worktree so the agent can work without directly modifying the developer's main working tree.
4. The selected adapter invokes the coding agent with the task instructions and relevant project context.
5. The agent's output is streamed to the frontend. The execution record retains status and output so the run can be inspected.
6. When execution finishes, the platform collects the Git diff. Supported test commands can be run against the task worktree.
7. The developer reviews the changed files and test outcome. If GitHub credentials and repository permissions are configured, the branch can be pushed and a pull request created.

The important distinction is that the platform records the engineering artifacts around the agent response: the task, runtime, worktree, output, diff, validation result, and delivery state. A successful model invocation alone is not treated as proof that the requested software change is complete.

## Understanding tasks versus workflows

A **task** is one unit of engineering work. It has an instruction, project context, execution configuration, status, and resulting changes. Tasks are useful for focused work such as fixing a bug, adding a feature, refactoring a module, or writing tests.

A **workflow** coordinates multiple tasks that together deliver a larger outcome. Each step can depend on earlier steps. For example:

```text
Analyse the existing API
          |
          v
Implement the endpoint
          |
          v
Update API documentation
          |
          v
Add and run tests
          |
          v
Review the resulting changes
```

Steps that do not depend on each other can be scheduled in parallel. Steps with dependencies wait for prerequisite work and can receive its output as context. The workflow layer therefore provides coordination beyond simply launching several independent chat sessions.

## Why runtime adapters matter

Different coding agents have different installation requirements, command-line interfaces, authentication methods, capabilities, and output behavior. The runtime adapter interface gives the rest of the platform a common integration point.

The platform can validate a runtime connection, invoke it with task context, stream or collect its output, and report its execution result through a consistent application-level contract. Adding another supported runtime should primarily require an adapter and its configuration rather than a redesign of the task system.

Runtime availability is environment-dependent. A runtime listed in the platform is not automatically installed or authenticated on every machine. Users must configure the corresponding CLI, endpoint, credentials, and permissions before that runtime can execute work.

## Core capabilities

### Project workspace and access control

- User registration and JWT-based authentication, including refresh-token rotation and revocation.
- Organizations, memberships, projects, and project workspaces.
- Organization roles and project-level roles: project admin, developer, reviewer, and viewer.
- Backend-enforced role checks and project-scoped data access.
- Project dashboard and cross-project task/workflow summaries scoped to the signed-in user.

### Coding-agent runtimes

A common runtime interface supports multiple execution adapters:

- Claude Code CLI
- OpenAI Codex CLI
- Gemini CLI
- Qwen CLI
- Ollama
- Docker Sandbox
- Custom runtime integration

Runtime connections and credentials are managed at organization scope. Stored provider credentials are encrypted at rest and are not returned by API responses. Runtime health checks call the actual local CLI or provider endpoint; an unavailable runtime is reported as not connected.

### Task execution and coding workspace

- Create project-scoped engineering tasks from natural-language instructions.
- Execute tasks against a real Git worktree and branch.
- Stream output and status updates using Server-Sent Events (SSE).
- Cancel active executions.
- Inspect real Git diffs and execution output.
- Run detected project tests (including supported pytest and npm workflows).
- Add review comments to changed code.
- Record execution attempts, task handoffs, and phase-level execution spans.
- Create GitHub pull requests from task branches when repository credentials and permissions are configured.

### Workflow orchestration

The Factory Supervisor coordinates multi-step engineering workflows:

- Dependency-aware step scheduling.
- Parallel execution for independent steps, using separate threads and database sessions.
- Capability-based runtime assignment.
- Shared context passed from completed prerequisite steps to dependent steps.
- Configurable, organization-scoped provider routing policies and fallback chains.
- Retry and handoff to another eligible runtime when policy and task configuration allow.
- Workflow-level cancellation and live progress.
- Versioned handover packages that preserve task context and the same Git worktree when switching runtimes.

Provider-native session IDs are not currently available across the supported adapters, so handoff is context-based rather than a native provider-session resume.

### Repository knowledge graph

The repository knowledge graph is intended to give the platform a structural view of a codebase rather than treating source files as unrelated text. Neo4j stores project and repository knowledge, including platform entities and parsed source-code structure.

For supported source files, ingestion discovers files and top-level symbols, then records relationships such as imports, dependencies within a repository, and recognized test-to-source mappings. This creates a navigable representation of how parts of a repository relate to one another. It can support future context selection and code navigation features; it should not be confused with a fully autonomous code-understanding engine.

The repository ingestion pipeline supports Python and TypeScript/JavaScript parsing, including file and top-level symbol discovery, import relationships, same-repository dependency edges, and recognized test-to-source mappings. Graph access is scoped through authenticated project context.

### Document retrieval (RAG)

Repository structure answers questions such as *which module imports this file?* Project documentation answers a different question: *what conventions, decisions, and domain rules should an agent follow?*

The document-knowledge pipeline provides project-scoped retrieval-augmented context for task execution. It makes selected project knowledge searchable and supplies relevant passages alongside a task, instead of requiring users to paste all background material into every instruction:

- Ingest plain text and Markdown content through the API.
- Split content into chunks.
- Generate embeddings using a local Ollama embedding model.
- Store vectors in PostgreSQL with pgvector.
- Retrieve semantically relevant chunks and add them to agent task context.

The current ingestion API is for text/Markdown content; it is not a general-purpose PDF or office-document parser.

### Collaboration and governance

AI-generated changes still need the same access control and review discipline as changes written by a developer. Authentication and role checks define who can access a project and its operations. Audit records and execution traces help explain what happened during a run, while notifications and presence features support collaboration in the workspace.

Implemented collaboration and governance capabilities include:

- Live project presence via WebSockets.
- Persistent notifications with live delivery for task outcomes.
- Organization audit-log API and frontend viewer.
- Execution usage metadata when a runtime actually supplies it.
- Per-attempt spans for execution, diff collection, PR push, and test execution.
- Heuristic prompt-injection scanning of retrieved document context and secret-pattern scanning of agent output.

Safety scans flag findings; they do not silently rewrite an agent's output.

## Architecture

```mermaid
flowchart TB
    U[Angular Web Application] -->|REST / SSE / WebSocket| API[FastAPI API]
    API --> AUTH[Authentication & RBAC]
    API --> TASKS[Task and Workflow Services]
    TASKS --> ORCH[Factory Supervisor]
    ORCH --> RUNTIME[Agent Runtime Adapters]
    RUNTIME --> CLI[Local Coding-Agent CLIs]
    RUNTIME --> OLLAMA[Ollama]
    RUNTIME --> DOCKER[Docker Sandbox]
    TASKS --> GIT[Git Worktree and GitHub Integration]
    API --> PG[(PostgreSQL + pgvector)]
    API --> NEO[(Neo4j Knowledge Graph)]
    TASKS --> RAG[Document Retrieval]
    RAG --> PG
    RAG --> OLLAMA
    GIT --> GH[Git Hosting / Pull Requests]
```

### Runtime model

The backend is a FastAPI application backed by PostgreSQL. Long-running task and workflow execution currently runs in background Python threads within the API process. SSE streams expose task/workflow progress, and WebSockets provide presence and notification delivery.

There is no Celery, RQ, Temporal, or external message broker in the current deployment.

## Technology stack

| Layer | Technology |
|---|---|
| Frontend | Angular, TypeScript, RxJS |
| Backend API | Python, FastAPI, Pydantic |
| Persistence and migrations | PostgreSQL, SQLAlchemy, Alembic |
| Vector search | pgvector |
| Embeddings / local model runtime | Ollama |
| Knowledge graph | Neo4j |
| Agent execution | Claude Code, Codex, Gemini CLI, Qwen CLI, Ollama, Docker Sandbox, custom adapter |
| Source control | Git worktrees, GitHub integration |
| Real-time communication | Server-Sent Events, WebSockets |
| Deployment | Docker Compose, Nginx |

## Getting started

### Prerequisites

For the Docker Compose setup:

- Docker Engine or Docker Desktop
- Docker Compose v2
- Ollama running on the host if you want to use document embeddings / RAG
- An Ollama embedding model pulled locally (default: `nomic-embed-text`)

For coding-agent execution, install and configure at least one supported runtime (CLI or provider API credentials). GitHub integration also requires the appropriate Git provider configuration.

### 1. Clone the repository

```bash
git clone https://github.com/AdityaJagtap18/software-factory.git
cd software-factory
```

### 2. Configure environment

Create a root `.env` file for values you want to pass into Docker Compose:

```dotenv
# Optional provider key used by the Compose backend
SF_GEMINI_API_KEY=

# Optional: set this if your host Ollama instance uses a non-default endpoint.
# The Compose file currently points the backend to host.docker.internal:11434.
```

The Compose file supplies development defaults for local PostgreSQL and Neo4j. **Do not use those defaults in a production deployment.** Set strong, unique secrets and review every exposed service and port before making the application accessible outside your machine.

### 3. Start the platform

```bash
docker compose up -d --build
```

Compose starts PostgreSQL, Neo4j, the FastAPI backend, and the Angular frontend served by Nginx.

### 4. Open the application

| Component | URL |
|---|---|
| Web application | http://localhost:4300 |
| Backend API | http://localhost:8020 |
| API health check | http://localhost:8020/api/v1/health |
| Neo4j Browser | http://localhost:7475 |

Register a user, create an organization, create a project, then configure the Git repository and coding-agent connection(s) you want to use.

### 5. Useful Docker commands

```bash
# Follow logs
docker compose logs -f backend
docker compose logs -f frontend
docker compose logs -f postgres
docker compose logs -f neo4j

# Check service status
docker compose ps

# Stop services (preserve named volumes)
docker compose down

# Stop services and remove persisted database volumes
# WARNING: this permanently deletes local PostgreSQL and Neo4j data.
docker compose down -v
```

### Service ports

| Service | Container port | Host port |
|---|---:|---:|
| Frontend (Nginx) | 80 | 4300 |
| Backend (FastAPI) | 8000 | 8020 |
| PostgreSQL | 5432 | 5433 |
| Neo4j HTTP | 7474 | 7475 |
| Neo4j Bolt | 7687 | 7688 |

The frontend uses a relative `/api/v1` URL in the production build. Nginx proxies `/api/` to the backend over the Compose network, so the browser accesses the application through one origin.

## Configuration

The backend uses the `SF_*` settings namespace. The exact settings and defaults are defined in `backend/app/core/config.py`.

Important settings to review:

| Setting | Purpose |
|---|---|
| `SF_DATABASE_URL` | PostgreSQL connection string |
| `SF_CORS_ORIGINS` | Allowed browser origins |
| `SF_JWT_SECRET` | JWT signing secret |
| `SF_CREDENTIAL_ENCRYPTION_KEY` | Fernet key used to encrypt stored credentials |
| `SF_NEO4J_URI` | Neo4j Bolt URI |
| `SF_NEO4J_USER` / `SF_NEO4J_PASSWORD` | Neo4j authentication |
| `OLLAMA_HOST` | Ollama endpoint used for embeddings |
| `SF_GEMINI_API_KEY` | Optional Gemini provider key |

Additional provider, runtime, Git integration, and sandbox settings are documented in the backend configuration and service code. Keep secrets out of source control.

For Ollama document embeddings, pull the configured model on the host:

```bash
ollama pull nomic-embed-text
```

The Compose backend is configured to reach host Ollama through `host.docker.internal:11434`.

## Local development

### Backend

```bash
cd backend

python -m venv .venv

# macOS / Linux
source .venv/bin/activate

# Windows PowerShell
# .venv\Scripts\Activate.ps1

pip install -r requirements.txt

# Start PostgreSQL and Neo4j from the repository root if needed:
# docker compose up -d postgres neo4j

# Apply database migrations
alembic upgrade head

# Run the API
uvicorn app.main:app --reload --host 0.0.0.0 --port 8010
```

Local backend development is configured to use port `8010` in the existing project setup. Confirm your `SF_DATABASE_URL`, `SF_NEO4J_URI`, and `OLLAMA_HOST` values point to the services you intend to use.

### Frontend

In another terminal:

```bash
cd frontend
npm install
npm start
```

The Angular development server runs at http://localhost:4200 and uses the development environment configuration to call the backend at http://localhost:8010/api/v1.

Build the frontend:

```bash
npm run build
```

## How execution works

A typical task moves through the following lifecycle:

1. **Task intake** — a user creates a task inside a project and supplies a natural-language description.
2. **Runtime validation** — the backend checks that the selected agent connection is currently usable.
3. **Workspace preparation** — the repository is prepared in a task-specific Git worktree and branch.
4. **Execution** — the adapter invokes the selected coding-agent runtime. Output is persisted and streamed as it arrives.
5. **Change collection** — the backend collects the real Git diff and execution metadata.
6. **Validation** — supported test commands can be detected and executed against the task worktree.
7. **Review and delivery** — users inspect the diff and review context; when configured and eligible, the branch is pushed and a GitHub pull request is opened.

A workflow is a set of tasks connected by dependencies. Independent steps may execute concurrently; dependent steps wait for their prerequisites and can receive their completed outputs as shared context.

## Project structure

```text
software-factory/
├── backend/
│   ├── app/
│   │   ├── api/routes/       # FastAPI route modules
│   │   ├── core/             # Settings, auth, security, encryption
│   │   ├── models/           # SQLAlchemy models
│   │   ├── schemas/          # Pydantic request/response schemas
│   │   └── services/         # Execution, orchestration, Git, RAG, graph
│   ├── alembic/              # Database migrations
│   ├── tests/                # Backend test suite
│   └── requirements.txt
├── frontend/
│   └── src/app/
│       ├── core/             # API clients and shared services
│       ├── features/         # Angular feature areas
│       └── shared/           # Reusable components
├── audit/                    # Architecture, security, test and gap audits
├── docs/                     # Implementation documentation
├── docker-compose.yml
├── PROJECT_CONTEXT.md
├── IMPLEMENTATION_STATE.md
├── DECISION_REGISTER.md
└── README.md
```

## Testing and verification

Run the backend tests from the backend directory:

```bash
cd backend
pytest -q
```

The repository's implementation record reports a full backend run of **222 passed, 0 failed** after Phase 6, using a freshly created isolated test database. Environment-dependent integrations may skip when the corresponding local service or CLI is unavailable (for example, Neo4j tests when Neo4j is not reachable).

Frontend checks used during implementation:

```bash
cd frontend
npx tsc --noEmit -p tsconfig.app.json
npm run build
```

The implementation record reports a successful Angular build after Phase 6. Results can vary with dependency versions and local configuration; run the commands in your own environment to verify the current checkout.

## Implementation status

The detailed status is maintained in [`IMPLEMENTATION_STATE.md`](IMPLEMENTATION_STATE.md). At the time of the latest recorded implementation update:

| Area | Status |
|---|---|
| Authentication, organizations, projects and RBAC | Implemented |
| Task execution, SSE streaming, cancellation and Git worktrees | Implemented |
| GitHub pull-request integration | Implemented; depends on configured credentials and repository permissions |
| Test execution and diff review comments | Implemented |
| Neo4j repository ingestion and dependency/test relationships | Implemented |
| Document ingestion, embeddings, pgvector retrieval and task-context injection | Implemented |
| Dependency-aware workflow orchestration and parallel steps | Implemented |
| Capability-based assignment and policy-controlled provider fallback | Implemented |
| Cross-runtime handoff | Implemented as context-based continuation |
| Notifications, audit-log UI, execution spans and safety flags | Implemented |
| Interactive graph tool-calling during agent execution (P5-4) | Not implemented |

## Known limitations

- **In-process execution:** task and workflow background work runs in Python threads inside the FastAPI process. There is no external durable job queue or distributed workflow engine. A production multi-replica deployment needs a different execution and coordination model.
- **Single-process real-time state:** project presence and notification WebSocket fan-out are in-memory and do not coordinate across multiple backend replicas.
- **Sandbox configuration:** Docker Sandbox is available, but sandboxing the local CLI adapters requires actual per-runtime sandbox images and explicit configuration. Do not assume every CLI adapter is isolated by default.
- **Provider-native sessions:** adapters do not expose a common provider session ID; cross-agent handoff resumes the same Git worktree using a context package, not a provider-native session.
- **Knowledge graph tool use:** the graph can be ingested and queried through API surfaces, but interactive graph tool-calling from inside an agent run (P5-4) is not implemented.
- **Document formats:** the RAG ingestion API supports plain text and Markdown; PDF, DOCX, HTML parsing, OCR, and reranking are outside the current scope.
- **Usage accounting:** token and duration usage is stored only when the selected runtime returns real usage metadata. Other runtimes may report no usage values.
- **Safety scanning:** current prompt-injection and secret detection are heuristic pattern scans, not a complete security boundary or an LLM-based review system.
- **External integrations:** successful agent execution and pull-request creation require the relevant local CLI, provider credentials, Git configuration, and repository permissions.

## Engineering documentation

For architecture and implementation detail, start here:

| Document | Description |
|---|---|
| [Project context](PROJECT_CONTEXT.md) | System map, architecture invariants and key code locations |
| [Implementation state](IMPLEMENTATION_STATE.md) | Current feature status and verification notes |
| [Decision register](DECISION_REGISTER.md) | Architectural decisions and rationale |
| [PRD requirement index](PRD_REQUIREMENT_INDEX.md) | Requirements and implementation traceability |
| [Next actions](NEXT_ACTIONS.md) | Engineering handover and outstanding work |
| [Current-state audit](audit/01-SOFTWARE_FACTORY_CURRENT_STATE.md) | Feature-by-feature status |
| [Architecture audit](audit/02-SOFTWARE_FACTORY_ARCHITECTURE.md) | As-built architecture |
| [Agent orchestration audit](audit/03-AGENT_ORCHESTRATION_AUDIT.md) | Runtime adapters and orchestration design |
| [Repository knowledge audit](audit/04-REPOSITORY_KNOWLEDGE_GRAPH_AUDIT.md) | Code ingestion and graph design |
| [RAG audit](audit/05-RAG_AND_KNOWLEDGE_AUDIT.md) | Document retrieval design |
| [Security audit](audit/06-SECURITY_AND_GOVERNANCE_AUDIT.md) | Security and governance findings |
| [Testing report](audit/07-TESTING_AND_VERIFICATION_REPORT.md) | Test evidence and verification scope |
| [Implementation gap analysis](audit/08-IMPLEMENTATION_GAP_ANALYSIS.md) | Remaining capability gaps |
| [Remaining roadmap](audit/09-SOFTWARE_FACTORY_REMAINING_ROADMAP.md) | Planned engineering work |
| [Engineering handover](audit/10-ENGINEERING_HANDOVER_SUMMARY.md) | Handover narrative |
| [Implementation changelog](audit/11-IMPLEMENTATION_CHANGELOG.md) | Chronological implementation record |

## Ownership & Attribution

**Software Factory** is an independent software product conceived, designed, and developed by **Aditya Jagtap**.

The project, including its original architecture, implementation, product design, documentation, and associated branding, is owned by Aditya Jagtap unless otherwise stated.

**Product:** Software Factory  
**Created and maintained by:** Aditya Jagtap  
**Copyright:** © 2026 Aditya Jagtap. All rights reserved.

The name *Software Factory* and its associated branding are used as the product identity of this project.

For permissions, collaboration, or licensing enquiries, please contact the repository owner.

> This repository is currently published without an open-source license. All rights are reserved.

No license file is currently present in the repository. Unless a license is added, the project should be treated as **all rights reserved**; do not assume it is open source.

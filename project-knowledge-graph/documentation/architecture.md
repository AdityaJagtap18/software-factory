# Software Factory — Architecture (as built, from the Knowledge Graph)

This document summarizes `data/project_graph.json`. Every claim here traces to a node or edge in that
graph; node ids are given in `code font` so you can look them up in the explorer.

## 1. Project overview

Software Factory (`project.software-factory`) is an AI-native software delivery platform: organizations
and projects, multi-provider coding-agent orchestration, Git integration, a repository knowledge graph,
RAG-based document retrieval, and approval/audit governance. It is **PARTIALLY_IMPLEMENTED** overall — a
real, tested backend core exists (auth, RBAC, task/workflow execution, Git integration, RAG) alongside
several capabilities that are either `PARTIALLY_IMPLEMENTED` or still `PLANNED` (a true multi-agent
Supervisor/Planner architecture, plan-approval gating, consistent sandboxing). See
`audit/08-IMPLEMENTATION_GAP_ANALYSIS.md`, which this graph encodes as `Requirement`/`Limitation` nodes.

## 2. Major subsystems (`Subsystem` nodes)

- **Identity & Access** (`subsystem.identity-access`) — JWT auth, organizations/projects, RBAC.
- **Agent Orchestration** (`subsystem.agent-orchestration`) — coding-agent connections, 7 runtime
  adapters, task/workflow execution, handoff.
- **Git Integration** (`subsystem.git-integration`) — GitHub App installs, repository connections,
  worktrees, webhooks.
- **Repository Knowledge Graph** (`subsystem.knowledge-graph`) — Neo4j graph + repository intelligence
  (dependency graph, Louvain communities, impact analysis).
- **RAG / Document Knowledge** (`subsystem.rag`) — ingest → chunk → embed → pgvector → retrieve.
- **Governance & Observability** (`subsystem.governance`) — approvals, audit log, notifications, presence,
  dashboard.
- **Security & Safety** (`subsystem.security`) — crypto, rate limiting, prompt/output safety scanning,
  sandboxing.

## 3. Component interactions

`backend.main` (FastAPI app) includes 16 routers (`Controller` nodes, `api.*`) under `/api/v1`. Each
route delegates to one or more `Service` nodes, which in turn read/write `DataModel` nodes persisted in
`db.postgres`, or (for the knowledge-graph subsystem) `db.neo4j`.

The central execution path:

```
api.tasks → service.task_execution → service.agent_runtime_adapters (CLI/API provider)
                                   → service.git_worktree (git subprocess)
                                   → service.knowledge_context (optional, Neo4j+Postgres)
                                   → service.safety (prompt/output scan)
                                   → core.crypto (credential decryption)
```

`service.workflow_execution` ("Factory Supervisor" in code comments) runs a workflow's steps against a
dependency graph, calling `service.agent_assignment` to pick a connection per step and `service.access`
to enforce project visibility.

## 4. Data flows

- **Task execution**: `model.task` → `service.task_execution` → adapter → streamed output persisted back
  onto `model.task.output` → optional `model.test_run` via `service.test_execution`/`service.test_runner`.
- **RAG**: `model.document` → `service.document_chunking` → `service.embeddings` (external HTTP) →
  `data.vector_store` (pgvector column on `model.document_chunk`) → `service.document_retrieval` similarity
  query → context block consumed by a prompt.
- **Knowledge graph sync**: `model.task`/`model.workflow`/`model.coding_agent_connection` (Postgres) →
  `service.knowledge_graph.sync_project()` → MERGE into `db.neo4j`. Code ingestion is a **separate**,
  disconnected path: `service.code_ingestion.scan_directory()` reads an arbitrary local filesystem path,
  not a connected Git repository (see `req.repo_graph_git_integration`, `PLANNED`).

## 5. External integrations

- **GitHub** (`infra.github_api`) via `service.github_app_adapter` — the only real Git provider
  implementation today (`decision.git_provider_scope`).
- **5 agent runtimes**: Claude Code, Codex, Gemini CLI, Qwen (all local-CLI, `subprocess`-based, run
  **unsandboxed** on the backend host — `limitation.cli_runtimes_unsandboxed`) and Ollama (direct HTTP API,
  reachable from Docker via `host.docker.internal:11434`).
- **External embedding service** (`ai.embedding_model`) — an HTTP endpoint whose identity is
  environment-configured, not hardcoded.
- **Optional `graphify` CLI** (`service.graphify_adapter`) — enriches the knowledge graph if the binary is
  present on the host; the service degrades honestly (`Optional[...]`) when it is not.

## 6. Storage architecture

Two databases, not one (`tradeoff.sqlite_vs_two_stores`):

- **PostgreSQL 16 + pgvector** (`db.postgres`) is the system of record for every relational entity (29
  `DataModel` nodes) and also hosts the RAG vector store (`data.vector_store`) via the pgvector extension.
- **Neo4j 5** (`db.neo4j`) holds a *projection* of a subset of Postgres entities (`Project`, `Task`,
  `Workflow`, `Connection`, `User`) plus a shallow `File —DEFINES→ Class/Function` code-structure slice.
  No constraints or indexes are defined by the application, and a live check found the graph **empty** at
  audit time — nothing currently triggers ingestion automatically.

## 7. AI architecture

`service.agent_runtime_base` defines one common adapter interface implemented by every runtime in
`service.agent_runtime_adapters`. `service.agent_registry` keeps `model.agent` rows in sync with the real
adapters (not a mocked list). There is no Supervisor/Planner/multi-agent-role layer yet
(`req.agent_orchestration`, `PLANNED`) — today it is a single-adapter, single-prompt runner per task.
RAG (`ai.rag_pipeline`) is a separate, fully `IMPLEMENTED` pipeline, built after an earlier project audit
found no RAG capability at all (`decision.rag_architecture_doc_open`).

## 8. Security architecture

- **AuthN**: bcrypt + JWT + hashed refresh tokens (`core.security`), rate-limited (`core.rate_limit`,
  scope limited to a single process).
- **AuthZ**: `security.rbac` — org/project membership + role dependency chain, enforced on 12+ routers and
  verified by a real cross-tenant-isolation test suite.
- **Secrets**: Fernet-encrypted provider credentials (`core.crypto`); the JWT secret and credential key in
  this environment's own `.env` were found still set to their insecure placeholder defaults
  (`security.dev_login_backdoor` cites the related dev-login bypass finding) — mitigated by a fail-fast
  startup guard (`core.config._validate_non_local_settings`) for any non-local environment.
- **Sandboxing**: only `ai.docker_sandbox_adapter` has verified isolation; the four LLM-CLI adapters do not
  (`limitation.cli_runtimes_unsandboxed`).
- **Prompt safety**: `service.safety` statically scans for injection patterns/secret leakage — an honesty
  layer, not a prompt firewall (`security.prompt_injection_gap`).

## 9. What the audit found that this graph intentionally preserves

The repository already contains a thorough set of audits (`audit/01`–`audit/11`) and a gap analysis
(`audit/08-IMPLEMENTATION_GAP_ANALYSIS.md`) produced by reading the source end-to-end and running the test
suite / a live Neo4j check. This graph treats those documents as primary evidence wherever they are more
authoritative than a fresh read would be (e.g. "the live Neo4j graph has 0 nodes" cannot be re-derived from
static source reading) and cites them directly in the relevant nodes' `evidence` arrays.

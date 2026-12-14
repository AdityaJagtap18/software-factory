import json, sys

nodes = []
edges = []
_node_ids = set()
_edge_ids = set()

def N(id, name, type, category, description, status="IMPLEMENTED", files=None, symbols=None,
      tech=None, tags=None, confidence=0.9, evidence=None, notes=""):
    if id in _node_ids:
        raise ValueError(f"dup node {id}")
    _node_ids.add(id)
    nodes.append({
        "id": id, "name": name, "type": type, "category": category,
        "description": description, "implementation_status": status,
        "source_files": files or [], "source_symbols": symbols or [],
        "technologies": tech or [], "tags": tags or [],
        "confidence": confidence, "evidence": evidence or [], "notes": notes
    })

def E(src, tgt, rel, description, evidence=None, confidence=0.9, status="IMPLEMENTED", id=None):
    eid = id or f"e.{src.split('.')[-1]}__{rel.lower()}__{tgt.split('.')[-1]}"
    if eid in _edge_ids:
        eid = eid + f".{len(edges)}"
    _edge_ids.add(eid)
    edges.append({
        "id": eid, "source": src, "target": tgt, "relationship": rel,
        "description": description, "evidence": evidence or [], "confidence": confidence,
        "implementation_status": status
    })

# ---------------------------------------------------------------------------
# A. PROJECT / SUBSYSTEM NODES
# ---------------------------------------------------------------------------
N("project.software-factory", "Software Factory", "Project", "project",
  "An AI-native software delivery platform: organizations/projects, multi-provider coding-agent "
  "orchestration, Git integration, a repository knowledge graph, RAG document retrieval, and "
  "approval/audit governance.",
  status="PARTIALLY_IMPLEMENTED",
  files=["README.md", "Software_Factory_Architecture_Decision_Log (1).md"],
  tags=["root"], confidence=1.0,
  evidence=["README.md", "docker-compose.yml"])

N("sub.backend", "Backend (FastAPI)", "SubProject", "project",
  "Python/FastAPI backend: REST + WebSocket + SSE API, SQLAlchemy/Postgres models, Neo4j knowledge "
  "graph, agent-runtime adapters, git integration, RAG retrieval.",
  files=["backend/app/main.py"], tech=["FastAPI", "SQLAlchemy", "Python"], confidence=1.0,
  evidence=["backend/app/main.py"])

N("sub.frontend", "Frontend (Angular)", "SubProject", "project",
  "Angular 22 single-page app: standalone components under feature folders, core auth/layout shell, "
  "shared diff/icon/model-picker utilities.",
  files=["frontend/src/app"], tech=["Angular", "TypeScript", "RxJS"], confidence=1.0,
  evidence=["frontend/package.json"])

N("sub.infra", "Infrastructure & Deployment", "SubProject", "project",
  "Docker Compose stack wiring Postgres(+pgvector), Neo4j, backend and frontend containers; no CI "
  "workflow exists in the repository.",
  status="PARTIALLY_IMPLEMENTED",
  files=["docker-compose.yml", "backend/Dockerfile", "frontend/Dockerfile"],
  confidence=0.95, evidence=["docker-compose.yml"],
  notes="No .github/workflows directory found in this repository checkout.")

for sid, name, desc in [
    ("subsystem.identity-access", "Identity & Access", "Authentication, organizations, projects, membership and RBAC."),
    ("subsystem.agent-orchestration", "Agent Orchestration", "Coding-agent connections, runtime adapters, task/workflow execution, handoff."),
    ("subsystem.git-integration", "Git Integration", "GitHub App installation, repository connections, worktrees, webhooks."),
    ("subsystem.knowledge-graph", "Repository Knowledge Graph", "Neo4j-backed code/task/workflow graph, ingestion, repository intelligence."),
    ("subsystem.rag", "RAG / Document Knowledge", "Document ingestion, chunking, embeddings, retrieval for agent context."),
    ("subsystem.governance", "Governance & Observability", "Approvals, audit log, notifications, presence, dashboard."),
    ("subsystem.security", "Security & Safety", "Crypto, rate limiting, prompt/output safety scanning, sandboxing."),
]:
    N(sid, name, "Subsystem", "project", desc, confidence=0.95, evidence=["backend/app/services/"])

E("project.software-factory", "sub.backend", "CONTAINS", "Project contains the backend subproject.")
E("project.software-factory", "sub.frontend", "CONTAINS", "Project contains the frontend subproject.")
E("project.software-factory", "sub.infra", "CONTAINS", "Project contains infra/deployment config.")
for sid in ["subsystem.identity-access","subsystem.agent-orchestration","subsystem.git-integration",
            "subsystem.knowledge-graph","subsystem.rag","subsystem.governance","subsystem.security"]:
    E("sub.backend", sid, "CONTAINS", "Backend is organized into this subsystem.")

# ---------------------------------------------------------------------------
# B. BACKEND CORE
# ---------------------------------------------------------------------------
N("backend.main", "FastAPI app entrypoint", "Backend", "architecture",
  "Creates the FastAPI app, CORS middleware, lifespan hook (ensure_schema, notification loop bind), "
  "and includes all 16 routers under /api/v1.",
  files=["backend/app/main.py"], symbols=["app", "_lifespan", "health"],
  tech=["FastAPI"], confidence=1.0, evidence=["backend/app/main.py"])

N("core.config", "Settings / environment config", "Component", "architecture",
  "Pydantic-settings Settings class (SF_ env prefix); fail-fast guard rejects placeholder secrets or "
  "dev-login outside local-dev environments.",
  files=["backend/app/core/config.py"], symbols=["Settings", "get_settings", "_validate_non_local_settings"],
  tech=["pydantic-settings"], confidence=1.0, evidence=["backend/app/core/config.py:61-79"])

N("core.security", "Auth primitives", "Component", "architecture",
  "bcrypt password hashing, HS256 JWT access tokens, opaque refresh tokens stored only as SHA-256 hashes.",
  files=["backend/app/core/security.py"], tech=["bcrypt", "PyJWT"], confidence=0.95,
  evidence=["audit/06-SECURITY_AND_GOVERNANCE_AUDIT.md:13"])

N("core.crypto", "Credential encryption", "Component", "architecture",
  "Fernet symmetric encryption of stored provider credentials, keyed by SHA-256 of SF_CREDENTIAL_ENCRYPTION_KEY.",
  files=["backend/app/core/crypto.py"], symbols=["decrypt_value"], tech=["cryptography(Fernet)"],
  confidence=0.95, evidence=["audit/06-SECURITY_AND_GOVERNANCE_AUDIT.md:46"])

N("core.database", "DB engine/session factory", "Component", "architecture",
  "SQLAlchemy engine and session factory for Postgres.",
  files=["backend/app/core/database.py"], tech=["SQLAlchemy", "psycopg2"], confidence=0.9)

N("core.rate_limit", "Auth rate limiter", "Middleware", "architecture",
  "In-memory sliding-window limiter applied to /auth/login, /auth/register, /auth/dev-login. "
  "Single-process scope only; docstring notes a shared store (e.g. Redis) is needed for multi-worker deployments.",
  status="PARTIALLY_IMPLEMENTED",
  files=["backend/app/core/rate_limit.py"], confidence=0.9,
  evidence=["audit/06-SECURITY_AND_GOVERNANCE_AUDIT.md:21"],
  notes="Resolved P0-3 in the security audit; scope limitation documented in its own docstring.")

for s,t,r,d in [
 ("backend.main","core.config","DEPENDS_ON","App reads settings at import time."),
 ("backend.main","core.database","DEPENDS_ON","Routers use DB sessions from this module."),
]:
    E(s,t,r,d)
E("core.security", "core.rate_limit", "PROTECTED_BY", "Login/register endpoints are rate-limited before auth logic runs.")

# ---------------------------------------------------------------------------
# C. DATA MODELS (Postgres, SQLAlchemy)
# ---------------------------------------------------------------------------
N("db.postgres", "PostgreSQL (pgvector)", "Database", "data",
  "Primary relational store; pgvector/pgvector:pg16 image adds vector-column support for RAG embeddings.",
  files=["docker-compose.yml"], tech=["PostgreSQL 16", "pgvector"], confidence=1.0,
  evidence=["docker-compose.yml:1-20"])

N("db.neo4j", "Neo4j", "Database", "data",
  "Graph database for the repository/task/workflow knowledge graph. No constraints or indexes are "
  "defined by the application; a live check found the graph empty (0 nodes).",
  status="PARTIALLY_IMPLEMENTED",
  files=["docker-compose.yml"], tech=["Neo4j 5 Community"], confidence=0.95,
  evidence=["audit/04-REPOSITORY_KNOWLEDGE_GRAPH_AUDIT.md:30-35,76-82"],
  notes="ensure_schema() no-ops if Neo4j unreachable at startup (best-effort).")

models = [
 ("model.user", "User", "user.py", "Platform account: email, hashed password, active flag."),
 ("model.organization", "Organization", "organization.py", "Tenant boundary; has OrgRole members."),
 ("model.organization_member", "OrganizationMember", "organization.py", "User membership + OrgRole in an Organization."),
 ("model.project", "Project", "project.py", "Belongs to an Organization; has ProjectMember/ProjectRole and Workspaces."),
 ("model.project_member", "ProjectMember", "project.py", "User membership + ProjectRole in a Project."),
 ("model.workspace", "Workspace", "project.py", "A workspace grouping inside a Project."),
 ("model.session", "Session", "session.py", "Refresh-token session record (hash only, never raw token)."),
 ("model.credential", "Credential", "agent_runtime.py", "Org-scoped secret (Fernet-encrypted) for a provider/runtime."),
 ("model.coding_agent_connection", "CodingAgentConnection", "agent_runtime.py", "One org's configured instance of a runtime adapter; unique per (org, runtime_slug)."),
 ("model.agent", "Agent", "agent.py", "Registry row synced from real adapters; AgentStatus enum."),
 ("model.task", "Task", "task.py", "Unit of coding work; FK to a CodingAgentConnection; TaskStatus/TaskPriority."),
 ("model.task_message", "TaskMessage", "task_message.py", "A turn in a task's conversation; TaskMessageRole."),
 ("model.workflow", "Workflow", "workflow.py", "A DAG of task steps with WorkflowStatus."),
 ("model.test_run", "TestRun", "test_run.py", "Result of executing tests for a task; TestFramework enum."),
 ("model.review_comment", "ReviewComment", "review_comment.py", "File/line-level comment on a task's diff."),
 ("model.approval", "Approval", "approval.py", "Human approval gate; ApprovalCategory/Status/Priority."),
 ("model.audit_log", "AuditLog", "audit.py", "Immutable record of a security/governance-relevant action."),
 ("model.notification", "Notification", "notification.py", "Durable, per-user notification row."),
 ("model.document", "Document", "document.py", "RAG source document."),
 ("model.document_chunk", "DocumentChunk", "document.py", "Chunk of a Document with its embedding vector."),
 ("model.git_installation", "GitInstallation", "git_integration.py", "GitHub App installation for an Organization."),
 ("model.repository_connection", "RepositoryConnection", "git_integration.py", "A connected repository for a Project."),
 ("model.webhook_event", "WebhookEvent", "git_integration.py", "Recorded inbound GitHub webhook event."),
 ("model.repository_intelligence_setting", "RepositoryIntelligenceSetting", "repository_intelligence.py", "Per-repo indexing configuration."),
 ("model.repository_indexing_run", "RepositoryIndexingRun", "repository_intelligence.py", "A repository-intelligence indexing run; IndexingRunStatus."),
 ("model.task_execution_attempt", "TaskExecutionAttempt", "orchestration.py", "One execution attempt of a task."),
 ("model.task_execution_span", "TaskExecutionSpan", "orchestration.py", "A traced span within an execution attempt."),
 ("model.task_handoff", "TaskHandoff", "orchestration.py", "A resumable handoff package between agents/attempts; HandoffStatus."),
 ("model.provider_routing_policy", "ProviderRoutingPolicy", "orchestration.py", "Org-level policy ranking providers/connections for assignment."),
]
for mid, name, fname, desc in models:
    N(mid, name, "DataModel", "data", desc, files=[f"backend/app/models/{fname}"], tech=["SQLAlchemy ORM"],
      confidence=0.9, evidence=[f"backend/app/models/{fname}"])
    E(mid, "db.postgres", "STORES_IN", f"{name} rows are persisted in PostgreSQL.")

for a,b,r,d in [
 ("model.organization_member","model.organization","DEPENDS_ON","Membership belongs to an Organization."),
 ("model.organization_member","model.user","DEPENDS_ON","Membership references a User."),
 ("model.project","model.organization","DEPENDS_ON","Project belongs to an Organization."),
 ("model.project_member","model.project","DEPENDS_ON","Membership belongs to a Project."),
 ("model.workspace","model.project","DEPENDS_ON","Workspace belongs to a Project."),
 ("model.task","model.project","DEPENDS_ON","Task belongs to a Project (via Workspace)."),
 ("model.task","model.coding_agent_connection","DEPENDS_ON","Task.coding_agent_connection_id is a plain FK to one connection."),
 ("model.task_message","model.task","DEPENDS_ON","Message belongs to a Task."),
 ("model.workflow","model.project","DEPENDS_ON","Workflow belongs to a Project."),
 ("model.test_run","model.task","DEPENDS_ON","TestRun belongs to a Task."),
 ("model.review_comment","model.task","DEPENDS_ON","Comment anchors to a Task's diff."),
 ("model.approval","model.project","DEPENDS_ON","Approval is scoped to a Project."),
 ("model.document_chunk","model.document","DEPENDS_ON","Chunk belongs to a Document."),
 ("model.repository_connection","model.git_installation","DEPENDS_ON","Connection uses a GitHub App installation."),
 ("model.repository_connection","model.project","DEPENDS_ON","Connection belongs to a Project."),
 ("model.webhook_event","model.repository_connection","DEPENDS_ON","Webhook event is tied to a repository connection."),
 ("model.repository_indexing_run","model.repository_connection","DEPENDS_ON","Indexing run targets a repository connection."),
 ("model.task_execution_attempt","model.task","DEPENDS_ON","Attempt belongs to a Task."),
 ("model.task_execution_span","model.task_execution_attempt","DEPENDS_ON","Span belongs to an execution attempt."),
 ("model.task_handoff","model.task","DEPENDS_ON","Handoff is created for a Task."),
 ("model.provider_routing_policy","model.organization","DEPENDS_ON","Routing policy is scoped to an Organization."),
 ("model.credential","model.organization","DEPENDS_ON","Credential is org-scoped."),
 ("model.coding_agent_connection","model.organization","DEPENDS_ON","Connection unique per (organization_id, runtime_slug)."),
]:
    E(a,b,r,d)
E("model.agent","model.coding_agent_connection","RELATED_TO","Agent registry row is synced from real adapter/connection state.")

# ---------------------------------------------------------------------------
# D. BACKEND SERVICES
# ---------------------------------------------------------------------------
services = [
 ("service.access", "access.py", "Computes visible-project set for list/dashboard endpoints (visible_project_ids).", "IMPLEMENTED", ["model.project","model.organization","model.user"]),
 ("service.agent_assignment", "agent_assignment.py", "Capability-based agent assignment/routing policy for workflow steps.", "IMPLEMENTED", ["model.coding_agent_connection","model.provider_routing_policy"]),
 ("service.agent_registry", "agent_registry.py", "Syncs the Agent DB table with real runtime adapters (sync_agent_registry).", "IMPLEMENTED", ["model.agent"]),
 ("service.audit", "audit.py", "Writes AuditLog rows from almost every route (record()).", "IMPLEMENTED", ["model.audit_log"]),
 ("service.code_ingestion", "code_ingestion.py", "Parses source files via Python ast (real) and a TS/JS regex (lightweight) into file/symbol pairs.", "PARTIALLY_IMPLEMENTED", []),
 ("service.dashboard", "dashboard.py", "Aggregates real org/project counts and recent activity; checks Postgres+Neo4j health.", "IMPLEMENTED", ["model.agent"]),
 ("service.document_chunking", "document_chunking.py", "Splits text into overlapping character windows for RAG (pure function, no deps).", "IMPLEMENTED", []),
 ("service.document_retrieval", "document_retrieval.py", "Document ingestion + semantic retrieval for RAG context (ingest_document, retrieve_relevant_chunks, build_rag_context).", "IMPLEMENTED", ["model.document","model.document_chunk"]),
 ("service.embeddings", "embeddings.py", "Real text embeddings via httpx call to an externally configured embedding service.", "IMPLEMENTED", []),
 ("service.git_sync", "git_sync.py", "Syncs real repository metadata on connection create/refresh.", "IMPLEMENTED", ["model.repository_connection"]),
 ("service.git_webhook", "git_webhook.py", "Inbound GitHub webhook handling with HMAC signature verification.", "IMPLEMENTED", ["model.webhook_event"]),
 ("service.git_worktree", "git_worktree.py", "Creates/resumes per-task git worktrees; real git subprocess execution; diff collection; branch push.", "IMPLEMENTED", ["model.task"]),
 ("service.graph_access", "graph_access.py", "Graph Access Service -- authorization boundary for Neo4j knowledge-graph reads.", "IMPLEMENTED", ["model.project"]),
 ("service.graphify_adapter", "graphify_adapter.py", "Wraps an OPTIONAL external 'graphify' CLI tool to extract code dependency manifests; find_graphify_cli() returns Optional.", "PARTIALLY_IMPLEMENTED", []),
 ("service.handoff", "handoff.py", "Agent replacement / resumable handoff: builds a handover package and resumes a task on a different connection.", "PARTIALLY_IMPLEMENTED", ["model.task_handoff","model.task"]),
 ("service.knowledge_context", "knowledge_context.py", "Builds a bounded, agent-readable context block from Neo4j+Postgres for coding-agent execution.", "PARTIALLY_IMPLEMENTED", ["model.repository_connection","model.task"]),
 ("service.knowledge_graph", "knowledge_graph.py", "Syncs tasks/workflows/repos/connections into Neo4j; ad-hoc local-path repo ingestion; graph read queries.", "PARTIALLY_IMPLEMENTED", []),
 ("service.model_catalog", "model_catalog_service.py", "Builds the available LLM model catalog per organization, decrypting stored provider credentials.", "IMPLEMENTED", ["model.credential"]),
 ("service.notifications", "notifications.py", "Durable Notification rows plus live WebSocket push via NotificationManager.", "IMPLEMENTED", ["model.notification"]),
 ("service.presence", "presence.py", "Tracks which users have a project workspace open; WebSocket broadcast (PresenceManager).", "IMPLEMENTED", []),
 ("service.repository_intelligence", "repository_intelligence_service.py", "Repository indexing, dependency graph, Louvain community detection, code search, impact analysis, history diff (~1150 lines, most complex service).", "IMPLEMENTED", ["model.repository_indexing_run","model.repository_intelligence_setting"]),
 ("service.safety", "safety.py", "Static regex-based scanning for prompt injection attempts and secret leakage in agent output (explicitly not an LLM-judge call).", "IMPLEMENTED", []),
 ("service.slugify", "slugify.py", "URL-safe slug generation utility.", "IMPLEMENTED", []),
 ("service.task_execution", "task_execution.py", "Runs a task against a coding-agent connection and streams real output (execute_task, execute_followup).", "IMPLEMENTED", ["model.task"]),
 ("service.test_execution", "test_execution.py", "Wires real test execution to a task's cloned worktree (run_tests_for_task).", "IMPLEMENTED", ["model.task","model.test_run"]),
 ("service.test_runner", "test_runner.py", "Executes tests for a worktree via subprocess, auto-detecting the framework (pytest etc.) and parsing a summary.", "IMPLEMENTED", []),
 ("service.workflow_execution", "workflow_execution.py", "Factory Supervisor: runs workflow steps against a dependency graph with per-step retry and connection assignment.", "IMPLEMENTED", ["model.workflow","model.task"]),
]
for sid, fname, desc, status, deps in services:
    N(sid, sid.split(".")[1].replace("_"," ").title(), "Service", "architecture", desc, status=status,
      files=[f"backend/app/services/{fname}"], confidence=0.9, evidence=[f"backend/app/services/{fname}"])
    for d in deps:
        E(sid, d, "DEPENDS_ON", f"{sid.split('.')[1]} reads/writes {d.split('.')[1]}.")

E("service.slugify", "model.organization", "DEPENDS_ON",
  "Used by organizations.py/projects.py to generate URL-safe slugs for new orgs/projects.",
  evidence=["backend/app/api/routes/organizations.py:18", "backend/app/api/routes/projects.py:27"],
  confidence=0.8)

# agent_runtime subpackage
N("service.agent_runtime_base", "Agent Runtime Interface (base.py)", "Service", "architecture",
  "Common adapter interface: CodingAgentRuntimeAdapter(ABC), Capability, CapabilityState (DECLARED/TESTED/VERIFIED), HealthCheckResult, ExecutionResult.",
  files=["backend/app/services/agent_runtime/base.py"], confidence=0.9)
N("service.agent_runtime_adapters", "Coding-agent adapters (adapters.py)", "Service", "architecture",
  "Concrete adapters: ClaudeCodeAdapter, CodexAdapter, GeminiCliAdapter, QwenAdapter, OllamaAdapter, "
  "DockerSandboxAdapter, CustomAdapter -- each wrapping a local CLI (subprocess) or a direct provider API "
  "call, with streaming execution and health probes. ~1340 lines, largest backend file.",
  files=["backend/app/services/agent_runtime/adapters.py"],
  symbols=["ClaudeCodeAdapter","CodexAdapter","GeminiCliAdapter","QwenAdapter","OllamaAdapter","DockerSandboxAdapter","CustomAdapter"],
  confidence=0.9, evidence=["backend/app/services/agent_runtime/adapters.py"])
N("service.agent_runtime_registry", "Adapter registry (registry.py)", "Service", "architecture",
  "all_adapters()/get_adapter(slug) lookup over the concrete adapter classes.",
  files=["backend/app/services/agent_runtime/registry.py"], confidence=0.9)
E("service.agent_runtime_adapters", "service.agent_runtime_base", "IMPLEMENTS", "Each adapter implements the common Agent Runtime Interface.")
E("service.agent_runtime_registry", "service.agent_runtime_adapters", "DEPENDS_ON", "Registry looks up concrete adapter classes by slug.")
E("service.agent_registry", "service.agent_runtime_registry", "DEPENDS_ON", "Registry sync reads real adapters from this module.")
E("service.task_execution", "service.agent_runtime_adapters", "CALLS", "execute_task() calls adapter.start_execution_streaming(...).",
  evidence=["backend/app/services/task_execution.py:60-209"])
E("service.task_execution", "service.git_worktree", "CALLS", "Task execution prepares/resumes a git worktree for the run.")
E("service.task_execution", "service.knowledge_context", "CALLS", "Task execution can build a knowledge-context block for the prompt.")
E("service.task_execution", "service.safety", "CALLS", "Task execution scans prompts/output via the safety module.", status="PARTIALLY_IMPLEMENTED")
E("service.task_execution", "core.crypto", "CALLS", "Credential is decrypted at point of use before being passed to an adapter.")
E("service.test_execution", "service.git_worktree", "DEPENDS_ON", "Test execution runs against the task's existing worktree.")
E("service.test_execution", "service.test_runner", "CALLS", "run_tests_for_task() delegates to test_runner.run_tests().")
E("service.workflow_execution", "service.agent_assignment", "CALLS", "Workflow execution assigns a connection to each step via this service.")
E("service.workflow_execution", "service.access", "DEPENDS_ON", "Workflow execution checks visible-project access.")
E("service.handoff", "service.git_worktree", "DEPENDS_ON", "Handoff package includes the worktree's git state.")
E("service.knowledge_graph", "service.code_ingestion", "CALLS", "ingest_repository() calls code_ingestion.scan_directory().")
E("service.knowledge_graph", "service.graphify_adapter", "CALLS", "Optional enrichment via an external graphify CLI if present.", status="PARTIALLY_IMPLEMENTED")
E("service.knowledge_graph", "db.neo4j", "WRITES_TO", "sync_project/ingest_repository MERGE nodes/relationships into Neo4j.")
E("service.knowledge_graph", "db.neo4j", "READS_FROM", "get_project_graph/get_code_graph/get_repository_graph read from Neo4j.")
E("service.knowledge_context", "db.neo4j", "READS_FROM", "Builds agent context by reading the Neo4j graph plus Postgres git-integration/task data.")
E("service.graph_access", "service.access", "DEPENDS_ON", "Graph access derives its scope from the same project-visibility rule.")
E("service.repository_intelligence", "service.graphify_adapter", "DEPENDS_ON", "Repository-intelligence can enrich its graph via the optional graphify CLI.")
E("service.document_retrieval", "service.document_chunking", "CALLS", "ingest_document() chunks text before embedding.")
E("service.document_retrieval", "service.embeddings", "CALLS", "retrieve_relevant_chunks()/build_rag_context() embed the query via this service.")
E("service.document_retrieval", "db.postgres", "READS_FROM", "DocumentChunk vectors (pgvector) are queried for nearest-neighbor retrieval.")
E("service.model_catalog", "core.crypto", "CALLS", "Decrypts stored provider credentials before building the catalog.")

# ---------------------------------------------------------------------------
# E. GIT PROVIDER SUBPACKAGE + AI PROVIDERS
# ---------------------------------------------------------------------------
N("service.git_provider_base", "Git Provider Interface (base.py)", "Service", "architecture",
  "ABC + dataclasses (RepositorySummary, CommitSummary, PullRequestSummary, BranchSummary, "
  "BranchComparison, MergeResult, CreatedRepository, GitProviderError).",
  files=["backend/app/services/git_provider/base.py"], confidence=0.9)
N("service.github_app_adapter", "GitHubAppAdapter", "Service", "architecture",
  "The only concrete Git provider implementation; mints GitHub App installation JWTs/tokens. "
  "Code comment states this is 'currently only' implementation -- GitLab/Bitbucket are PLANNED.",
  status="IMPLEMENTED",
  files=["backend/app/services/git_provider/github_app.py"],
  symbols=["GitHubAppAdapter","_build_app_jwt","_mint_installation_token"],
  confidence=0.9, evidence=["backend/app/services/git_provider/github_app.py"])
N("infra.github_api", "GitHub REST/App API", "ExternalAPI", "infrastructure",
  "External GitHub API consumed via the GitHub App installation flow for repo access, webhooks, PRs.",
  files=["backend/app/services/git_provider/github_app.py"], tech=["GitHub App"], confidence=0.85)
E("service.github_app_adapter", "service.git_provider_base", "IMPLEMENTS", "GitHubAppAdapter implements the Git Provider Interface.")
E("service.github_app_adapter", "infra.github_api", "COMMUNICATES_WITH", "Adapter calls the real GitHub REST/App API.")
E("service.git_sync", "service.github_app_adapter", "CALLS", "Repository sync delegates to the configured Git provider adapter.")
E("service.git_webhook", "infra.github_api", "CONSUMES", "Inbound webhook payloads originate from GitHub.")
N("decision.git_provider_scope", "Only GitHub is a real Git provider today", "DesignDecision", "engineering_knowledge",
  "GitLab/Bitbucket providers are planned via the same interface but not implemented.", status="PLANNED",
  evidence=["backend/app/services/git_provider/github_app.py (code comment: 'currently only' implementation)"],
  confidence=0.85)
E("service.github_app_adapter", "decision.git_provider_scope", "JUSTIFIED_BY", "Single-provider scope is a stated, not accidental, current limitation.")

# AI providers / LLM nodes (from adapters.py)
providers = [
 ("ai.claude_code", "Claude Code adapter", "LLM", "Local CLI adapter wrapping the Claude Code tool; subprocess-based, streaming output.", "IMPLEMENTED"),
 ("ai.codex", "Codex adapter", "LLM", "Local CLI adapter wrapping the Codex tool.", "IMPLEMENTED"),
 ("ai.gemini_cli", "Gemini CLI adapter", "LLM", "Local CLI adapter wrapping Gemini CLI.", "IMPLEMENTED"),
 ("ai.qwen_cli", "Qwen CLI adapter", "LLM", "Local CLI adapter wrapping Qwen CLI (per PROJECT_CONTEXT, used for local-runtime/Ollama wiring).", "IMPLEMENTED"),
 ("ai.ollama", "Ollama adapter", "AIProvider", "Direct API adapter to a locally-running Ollama server (reachable via host.docker.internal in Docker Compose).", "IMPLEMENTED"),
]
for pid, name, typ, desc, status in providers:
    N(pid, name, typ, "ai", desc, status=status, files=["backend/app/services/agent_runtime/adapters.py"],
      tech=["subprocess"] if "CLI" in name or "Code" in name else ["HTTP API"], confidence=0.85,
      evidence=["backend/app/services/agent_runtime/adapters.py"])
    E(pid, "service.agent_runtime_adapters", "IMPLEMENTED_IN", f"{name} is one of the adapter classes in adapters.py.")

N("ai.docker_sandbox_adapter", "Docker Sandbox adapter", "AIProvider", "ai",
  "Adapter that runs execution inside a Docker container for filesystem/resource isolation; the only "
  "adapter with verified sandbox isolation. Per-runtime sandbox images (claude_code_sandbox_image etc.) "
  "are opt-in via config and empty by default.",
  status="PARTIALLY_IMPLEMENTED",
  files=["backend/app/services/agent_runtime/adapters.py", "backend/app/core/config.py"],
  confidence=0.9, evidence=["audit/08-IMPLEMENTATION_GAP_ANALYSIS.md section 17"])
E("ai.docker_sandbox_adapter", "service.agent_runtime_adapters", "IMPLEMENTED_IN", "DockerSandboxAdapter class.")
N("infra.docker_engine", "Docker Engine", "Container", "infrastructure",
  "Local Docker daemon used by DockerSandboxAdapter for isolated execution and by docker-compose for the dev stack.",
  files=["docker-compose.yml"], confidence=0.9)
E("ai.docker_sandbox_adapter", "infra.docker_engine", "DEPENDS_ON", "Sandbox adapter checks Docker daemon status and launches containers.")

N("limitation.cli_runtimes_unsandboxed", "4 of 5 agent runtimes run unsandboxed on the host", "Limitation", "engineering_knowledge",
  "Claude Code, Codex, Gemini CLI and Qwen execute directly via subprocess on the backend host with no "
  "sandboxing, network restriction, or resource limiting beyond their working directory.",
  status="PARTIALLY_IMPLEMENTED", confidence=0.9,
  evidence=["audit/06-SECURITY_AND_GOVERNANCE_AUDIT.md section 5", "audit/08-IMPLEMENTATION_GAP_ANALYSIS.md section 17"])
for pid in ["ai.claude_code","ai.codex","ai.gemini_cli","ai.qwen_cli"]:
    E(pid, "limitation.cli_runtimes_unsandboxed", "HAS_LIMITATION", "This adapter runs unsandboxed on the backend host today.")

# ---------------------------------------------------------------------------
# F. RAG / AI PIPELINE
# ---------------------------------------------------------------------------
N("ai.embedding_model", "External embedding service", "EmbeddingModel", "ai",
  "Text embeddings produced by an externally configured HTTP embedding endpoint (model identity is "
  "env-configured, not hardcoded in this codebase).",
  status="IMPLEMENTED", files=["backend/app/services/embeddings.py"], tech=["httpx"], confidence=0.8,
  evidence=["backend/app/services/embeddings.py"])
N("ai.rag_pipeline", "Document RAG pipeline", "RAGPipeline", "ai",
  "Ingest -> chunk -> embed -> store (pgvector) -> retrieve-by-similarity -> build prompt context.",
  status="IMPLEMENTED", files=["backend/app/services/document_retrieval.py"], confidence=0.85,
  evidence=["backend/app/services/document_retrieval.py"],
  notes="Contrasts with the audit's finding that an earlier phase of the project had NO RAG at all; "
        "this capability was since built (document_chunking/document_retrieval/embeddings + pgvector).")
N("data.vector_store", "pgvector embedding store", "VectorStore", "data",
  "DocumentChunk.embedding column stored in Postgres via the pgvector extension.",
  files=["backend/app/models/document.py"], tech=["pgvector"], confidence=0.85)
E("ai.rag_pipeline", "service.document_chunking", "CONSUMES", "Pipeline stage: chunking.")
E("ai.rag_pipeline", "ai.embedding_model", "CONSUMES", "Pipeline stage: embedding.")
E("ai.rag_pipeline", "data.vector_store", "WRITES_TO", "Pipeline stage: vector storage.")
E("ai.rag_pipeline", "data.vector_store", "READS_FROM", "Pipeline stage: similarity retrieval.")
E("service.document_retrieval", "ai.rag_pipeline", "IMPLEMENTS", "document_retrieval.py implements the RAG pipeline end-to-end.")
E("model.document_chunk", "data.vector_store", "STORES_IN", "Chunk embeddings live in the pgvector-backed column.")

N("decision.rag_architecture_doc_open", "RAG vs. graph vs. keyword mix was an open architecture question", "DesignDecision", "engineering_knowledge",
  "The project's own Architecture Decision Log listed the retrieval mix (graph / keyword / vector) as "
  "undecided at the time of an earlier audit; a pgvector-based RAG pipeline has since been built.",
  status="IMPLEMENTED", confidence=0.75,
  evidence=["audit/08-IMPLEMENTATION_GAP_ANALYSIS.md section 15"])
E("ai.rag_pipeline", "decision.rag_architecture_doc_open", "JUSTIFIED_BY", "pgvector was chosen as 'the natural fit given the existing PostgreSQL dependency.'")

N("knowledge_ctx.prompt", "Agent instruction / task prompt", "Prompt", "ai",
  "The task's description or title is passed close to verbatim as the prompt to whichever adapter is "
  "configured; optionally prefixed with a bounded knowledge-context block.",
  status="IMPLEMENTED", files=["backend/app/services/task_execution.py"], confidence=0.85,
  evidence=["audit/06-SECURITY_AND_GOVERNANCE_AUDIT.md section 4"])
E("service.task_execution", "knowledge_ctx.prompt", "PRODUCES", "execute_task() builds the prompt sent to the adapter.")
E("knowledge_ctx.prompt", "ai.claude_code", "CONSUMES", "Prompt is sent to whichever adapter the connection resolves to.")
E("service.knowledge_context", "knowledge_ctx.prompt", "PRODUCES", "Context block is prepended to the prompt when available.", status="PARTIALLY_IMPLEMENTED")

# ---------------------------------------------------------------------------
# G. API ROUTES / CONTROLLERS
# ---------------------------------------------------------------------------
routes = [
 ("api.auth", "auth.py", "POST /login, /refresh, /logout, /dev-login (GET+POST); GET /me.", "service.agent_runtime_registry" , None),
 ("api.organizations", "organizations.py", "CRUD on organizations and their members.", None, "model.organization"),
 ("api.projects", "projects.py", "GET/PATCH /projects/{id}; members; workspaces.", "service.access", "model.project"),
 ("api.agent_runtimes", "agent_runtimes.py", "Coding-agent runtimes, agents, model catalog, connections, recheck.", "service.agent_registry", "model.coding_agent_connection"),
 ("api.tasks", "tasks.py", "Task CRUD, start/cancel/diff/messages/stream (SSE), test-runs. Largest route file (572 lines, 26 Depends).", "service.task_execution", "model.task"),
 ("api.workflows", "workflows.py", "Workflow CRUD, start/cancel/stream (SSE).", "service.workflow_execution", "model.workflow"),
 ("api.presence", "presence.py", "WebSocket /projects/{id}/presence/ws; manual JWT decode via query param.", "service.presence", None),
 ("api.knowledge", "knowledge.py", "POST sync; GET graph; GET code-graph.", "service.knowledge_graph", None),
 ("api.dashboard", "dashboard.py", "GET /dashboard/summary.", "service.dashboard", None),
 ("api.git_integration", "git_integration.py", "Installations, repository connections, branches, compare, create-repository, GitHub webhook. Largest Depends surface (22).", "service.git_sync", "model.repository_connection"),
 ("api.approvals", "approvals.py", "GET/POST approvals; decide.", None, "model.approval"),
 ("api.documents", "documents.py", "GET/DELETE project documents.", "service.document_retrieval", "model.document"),
 ("api.orchestration", "orchestration.py", "Task handoff, handoffs, attempts, spans, routing-policies CRUD.", "service.handoff", "model.task_handoff"),
 ("api.notifications", "notifications.py", "List, unread-count, mark-read.", "service.notifications", "model.notification"),
 ("api.audit_log", "audit_log.py", "Read-only surface over AuditLog rows written by service.audit.", None, "model.audit_log"),
 ("api.repository_intelligence", "repository_intelligence.py", "15 endpoints: overview, graph, graph/neighbors, node details, search, dependencies, impact analysis, history/diff, indexing, settings.", "service.repository_intelligence", None),
]
for rid, fname, desc, svc, model in routes:
    N(rid, rid.split(".")[1].replace("_"," ").title() + " routes", "Controller", "architecture", desc,
      files=[f"backend/app/api/routes/{fname}"], tech=["FastAPI APIRouter"], confidence=0.9,
      evidence=[f"backend/app/api/routes/{fname}"])
    E(rid, "backend.main", "RELATED_TO", "Router is included by the FastAPI app under /api/v1.")
    if svc:
        E(rid, svc, "CALLS", f"Route handlers call into {svc.split('.')[1]}.")
    if model:
        E(rid, model, "DEPENDS_ON", f"Route reads/writes {model.split('.')[1]} records.")

N("security.rbac", "Project/Org RBAC", "SecurityControl", "engineering_knowledge",
  "require_org_member/require_org_admin/require_project_access/effective_project_role dependencies; "
  "ProjectContext.require_role() enforced across tasks/workflows/projects/git_integration/knowledge routes.",
  status="IMPLEMENTED", files=["backend/app/api/deps.py", "backend/app/services/access.py"], confidence=0.9,
  evidence=["audit/06-SECURITY_AND_GOVERNANCE_AUDIT.md section 2"])
for rid in ["api.tasks","api.workflows","api.projects","api.git_integration","api.knowledge","api.organizations",
            "api.agent_runtimes","api.orchestration","api.approvals","api.documents","api.audit_log","api.repository_intelligence"]:
    E(rid, "security.rbac", "PROTECTED_BY", "Route depends on the shared org/project membership + role dependency chain.")

E("api.auth", "core.security", "CALLS", "Login/register/refresh use JWT + bcrypt primitives.")
E("api.auth", "core.rate_limit", "PROTECTED_BY", "Login/register/dev-login are rate-limited.")

N("security.dev_login_backdoor", "/auth/dev-login passwordless bypass", "FailureScenario", "engineering_knowledge",
  "A passwordless login endpoint that issues real tokens; guarded by SF_DEV_QUICK_LOGIN_ENABLED and "
  "settings.is_local_dev, but found enabled in this environment's checked-in .env. Non-local startup "
  "now fails fast (_validate_non_local_settings) if this flag or placeholder secrets are present.",
  status="PARTIALLY_IMPLEMENTED", files=["backend/app/api/routes/auth.py","backend/app/core/config.py"],
  confidence=0.9, evidence=["audit/06-SECURITY_AND_GOVERNANCE_AUDIT.md section 1 (P0 finding)"])
E("api.auth", "security.dev_login_backdoor", "HANDLES_FAILURE", "Route gates the backdoor behind two independent flags.")
E("core.config", "security.dev_login_backdoor", "HANDLES_FAILURE", "_validate_non_local_settings fails startup if this flag is set outside local-dev.")

N("security.prompt_injection_gap", "No prompt-injection-specific control", "Limitation", "engineering_knowledge",
  "Task description/title is passed close to verbatim as the prompt; service.safety provides static "
  "regex scanning for injection patterns and secret leakage, but this is explicitly an honesty/detection "
  "layer, not a prompt firewall or sanitizer.",
  status="PARTIALLY_IMPLEMENTED", confidence=0.85,
  evidence=["audit/06-SECURITY_AND_GOVERNANCE_AUDIT.md section 4"])
E("service.safety", "security.prompt_injection_gap", "HAS_LIMITATION", "safety.py mitigates but does not fully close this gap.")
E("service.task_execution", "security.prompt_injection_gap", "HAS_LIMITATION", "Prompt is passed with no system/user role separation beyond what each CLI itself imposes.")

# ---------------------------------------------------------------------------
# H. TESTS
# ---------------------------------------------------------------------------
tests = [
 ("test.test_agent_registry", "test_agent_registry.py", "service.agent_registry"),
 ("test.test_agent_runtimes", "test_agent_runtimes.py", "service.agent_runtime_adapters"),
 ("test.test_approvals", "test_approvals.py", "api.approvals"),
 ("test.test_audit_log", "test_audit_log.py", "service.audit"),
 ("test.test_auth", "test_auth.py", "api.auth"),
 ("test.test_cli_sandboxing", "test_cli_sandboxing.py", "ai.docker_sandbox_adapter"),
 ("test.test_code_ingestion", "test_code_ingestion.py", "service.code_ingestion"),
 ("test.test_config_security", "test_config_security.py", "core.config"),
 ("test.test_cost_tracking", "test_cost_tracking.py", "service.task_execution"),
 ("test.test_dashboard", "test_dashboard.py", "service.dashboard"),
 ("test.test_docker_sandbox", "test_docker_sandbox.py", "ai.docker_sandbox_adapter"),
 ("test.test_document_chunking", "test_document_chunking.py", "service.document_chunking"),
 ("test.test_documents", "test_documents.py", "service.document_retrieval"),
 ("test.test_git_integration", "test_git_integration.py", "service.git_sync"),
 ("test.test_git_worktree", "test_git_worktree.py", "service.git_worktree"),
 ("test.test_graph_access", "test_graph_access.py", "service.graph_access"),
 ("test.test_knowledge", "test_knowledge.py", "service.knowledge_graph"),
 ("test.test_model_catalog", "test_model_catalog.py", "service.model_catalog"),
 ("test.test_notifications", "test_notifications.py", "service.notifications"),
 ("test.test_organizations_and_projects", "test_organizations_and_projects.py", "security.rbac"),
 ("test.test_presence", "test_presence.py", "service.presence"),
 ("test.test_repository_intelligence", "test_repository_intelligence.py", "service.repository_intelligence"),
 ("test.test_safety", "test_safety.py", "service.safety"),
 ("test.test_task_test_runs", "test_task_test_runs.py", "service.test_execution"),
 ("test.test_tasks", "test_tasks.py", "api.tasks"),
 ("test.test_test_runner", "test_test_runner.py", "service.test_runner"),
 ("test.test_workflows", "test_workflows.py", "service.workflow_execution"),
]
for tid, fname, target in tests:
    N(tid, fname.replace(".py",""), "Test", "engineering_knowledge",
      f"pytest suite exercising {target.split('.')[1]}.", files=[f"backend/tests/{fname}"],
      tech=["pytest"], confidence=0.85, evidence=[f"backend/tests/{fname}"])
    E(target, tid, "TESTED_BY", f"{target.split('.')[1]} is exercised by {fname}.")

N("test.no_frontend_tests", "No frontend unit tests found in this audit's scope", "Limitation", "engineering_knowledge",
  "Angular `ng test`/vitest is configured in package.json but no feature-level *.spec.ts coverage was "
  "confirmed during this audit pass.", status="UNVERIFIED", confidence=0.5,
  evidence=["frontend/package.json (vitest devDependency present)"])

# ---------------------------------------------------------------------------
# I. FRONTEND
# ---------------------------------------------------------------------------
N("frontend.auth_core", "Auth core module", "Module", "architecture",
  "auth.guard.ts (route guard), auth.interceptor.ts (attaches JWT), auth.service.ts (login/refresh/token storage), auth.models.ts.",
  files=["frontend/src/app/core/auth"], confidence=0.85, evidence=["frontend/src/app/core/auth"])
N("frontend.layout_shell", "App shell / layout", "Component", "architecture",
  "app-shell.component.ts: single shell wrapping routed features with nav/sidebar chrome.",
  files=["frontend/src/app/core/layout"], confidence=0.85)
E("frontend.layout_shell", "frontend.auth_core", "DEPENDS_ON", "Shell routes are guarded by the auth module.")

fe_features_real = [
 ("fe.approvals", "Approvals feature", "approvals", "Approval queue/decide UI.", ["api.approvals"], 150),
 ("fe.audit_log", "Audit log feature", "audit-log", "Org audit trail viewer.", ["api.audit_log"], 54),
 ("fe.login", "Login feature", "auth", "Login form.", ["api.auth"], 151),
 ("fe.knowledge_graph_ui", "Project Knowledge Graph UI", "knowledge", "Existing project-level 'knowledge graph' view; backed by /knowledge/graph and /knowledge/code-graph.", ["api.knowledge"], 352),
 ("fe.projects", "Projects feature", "projects", "Project list.", ["api.projects"], 234),
 ("fe.task_workspace", "Task Workspace feature", "task-workspace", "Task detail: diff, messages, test runs, review comments.", ["api.tasks"], 475),
 ("fe.workflows", "Workflow detail feature", "workflows", "Workflow run detail view.", ["api.workflows"], 66),
 ("fe.dashboard", "Dashboard feature", "dashboard", "Org/project summary.", ["api.dashboard"], 83),
 ("fe.project_workspace", "Project Workspace feature", "project-workspace", "Main project shell (tasks, workflows, presence, knowledge, git); mixes real services with MockDataService.", ["api.tasks","api.workflows"], 670),
 ("fe.repository_intelligence_ui", "Repository Intelligence UI", "repository-intelligence", "Existing standalone code-dependency graph explorer: nodes/neighbors/impact/dependencies/history. Largest feature file.", ["api.repository_intelligence"], 1240),
 ("fe.settings", "Settings feature", "settings", "Org/runtime/git settings; partially mocked.", ["api.agent_runtimes","api.git_integration"], 233),
]
for fid, name, dirname, desc, apis, lines in fe_features_real:
    N(fid, name, "Component", "architecture", desc, files=[f"frontend/src/app/features/{dirname}"],
      tech=["Angular"], confidence=0.85, evidence=[f"frontend/src/app/features/{dirname}"],
      notes=f"~{lines} lines.")
    E(fid, "frontend.layout_shell", "DEPENDS_ON", "Feature is routed inside the app shell.")
    for a in apis:
        E(fid, a, "CALLS", f"{name} calls backend endpoints in {a.split('.')[1]}.")

fe_features_stub = [
 ("fe.agents_stub", "Agents feature (placeholder)", "agents", 40),
 ("fe.artifacts_stub", "Artifacts feature (placeholder)", "artifacts", 46),
 ("fe.code_review_stub", "Code Review feature (placeholder)", "code-review", 43),
 ("fe.monitoring_stub", "Monitoring feature (placeholder)", "monitoring", 43),
 ("fe.prompts_stub", "Prompt Registry feature (placeholder)", "prompts", 49),
 ("fe.providers_stub", "Provider Management feature (placeholder)", "providers", 35),
]
for fid, name, dirname, lines in fe_features_stub:
    N(fid, name, "Component", "architecture",
      f"UI shell over static MockDataService data only; not wired to any backend route; ~{lines} lines.",
      status="PLANNED", files=[f"frontend/src/app/features/{dirname}"], confidence=0.85,
      evidence=[f"frontend/src/app/features/{dirname}"])
    E(fid, "frontend.layout_shell", "DEPENDS_ON", "Feature is routed inside the app shell.")

N("debt.mock_data_service", "MockDataService used in shipped features", "TechnicalDebt", "engineering_knowledge",
  "6 features are entirely mock-data stubs, and 2 more (project-workspace, settings) mix real services "
  "with MockDataService for parts of their UI.", status="PARTIALLY_IMPLEMENTED", confidence=0.85,
  evidence=["frontend/src/app/features/approvals/approvals.component.ts:22-27 (per audit 08 item 9)"])
for fid in ["fe.agents_stub","fe.artifacts_stub","fe.code_review_stub","fe.monitoring_stub","fe.prompts_stub",
            "fe.providers_stub","fe.project_workspace","fe.settings"]:
    E(fid, "debt.mock_data_service", "HAS_LIMITATION", "Feature depends on MockDataService for some or all of its data.")

N("collision.graph_uis", "Two graph UIs already exist", "Requirement", "engineering_knowledge",
  "fe.knowledge_graph_ui (project-level task/workflow/repo graph) and fe.repository_intelligence_ui "
  "(source-code dependency graph) both predate this deliverable; the new standalone explorer in "
  "project-knowledge-graph/explorer is a third, deliberately distinct artifact: a project-management/"
  "engineering-knowledge graph over THIS repository itself, not a live view of either in-app feature.",
  confidence=0.95, evidence=["frontend/src/app/features/knowledge/knowledge-graph.component.ts",
                               "frontend/src/app/features/repository-intelligence/repository-intelligence.component.ts"])
E("fe.knowledge_graph_ui", "collision.graph_uis", "RELATED_TO", "One of the two pre-existing graph UIs.")
E("fe.repository_intelligence_ui", "collision.graph_uis", "RELATED_TO", "The other pre-existing graph UI (source-code dependency graph).")

# ---------------------------------------------------------------------------
# J. INFRASTRUCTURE / DEPLOYMENT
# ---------------------------------------------------------------------------
N("infra.docker_compose", "docker-compose.yml", "Deployment", "infrastructure",
  "Orchestrates postgres(pgvector), neo4j, backend, frontend containers for local/dev deployment. "
  "Host ports deliberately offset (8020, 4300, 5433, 7475/7688) to avoid colliding with other local projects.",
  files=["docker-compose.yml"], confidence=0.95, evidence=["docker-compose.yml"])
N("infra.backend_dockerfile", "Backend Dockerfile", "Container", "infrastructure",
  "Builds the FastAPI backend image; entrypoint runs alembic upgrade head then uvicorn.",
  files=["backend/Dockerfile"], confidence=0.9)
N("infra.frontend_dockerfile", "Frontend Dockerfile", "Container", "infrastructure",
  "Builds the Angular production bundle and serves it via nginx.",
  files=["frontend/Dockerfile", "frontend/nginx.conf"], confidence=0.9)
N("infra.alembic", "Alembic migrations", "Worker", "infrastructure",
  "Schema migration tool; `alembic upgrade head` runs automatically in the backend container's startup command.",
  files=["backend/alembic"], tech=["Alembic"], confidence=0.9)
N("infra.ci", "Continuous Integration", "CIWorkflow", "infrastructure",
  "No .github/workflows directory exists in this repository checkout -- there is no CI pipeline.",
  status="PLANNED", confidence=0.95, notes="Verified by directory search during this audit; absence, not a parsing gap.")

E("infra.docker_compose", "db.postgres", "CONTAINS", "Compose defines the postgres service.")
E("infra.docker_compose", "db.neo4j", "CONTAINS", "Compose defines the neo4j service.")
E("infra.docker_compose", "infra.backend_dockerfile", "CONTAINS", "Compose builds the backend from this Dockerfile.")
E("infra.docker_compose", "infra.frontend_dockerfile", "CONTAINS", "Compose builds the frontend from this Dockerfile.")
E("infra.backend_dockerfile", "infra.alembic", "TRIGGERS", "Container startup command runs migrations before uvicorn.")
E("ai.ollama", "infra.docker_compose", "RELATED_TO", "Backend container reaches host-run Ollama via host.docker.internal:11434.")
E("sub.infra", "infra.ci", "HAS_LIMITATION", "No automated CI/test-on-push pipeline exists.")

# ---------------------------------------------------------------------------
# K. ENGINEERING DECISIONS / TRADEOFFS / REQUIREMENTS (from audit/08)
# ---------------------------------------------------------------------------
gap_items = [
 ("req.agent_orchestration", "Supervisor + Planner + Agent Registry", "Requirement",
  "Decision Log calls for a central Supervisor + Planner + specialized Agent Workers with a real Agent "
  "Registry, shared workflow state, task contracts, policy-controlled routing/fallback.",
  "PLANNED", ["service.task_execution","service.agent_registry"],
  "audit/08-IMPLEMENTATION_GAP_ANALYSIS.md section 1"),
 ("req.agent_handoff", "Resumable agent handoff", "Requirement",
  "A replacement agent should receive full task state (plan, repo state, logs, test results, review "
  "comments) rather than restarting from scratch.",
  "PARTIALLY_IMPLEMENTED", ["service.handoff"],
  "audit/08-IMPLEMENTATION_GAP_ANALYSIS.md section 2"),
 ("req.provider_routing", "Policy-controlled provider routing & cost tracking", "Requirement",
  "Multi-provider fallback, model version pinning, cost/usage accounting, execution tracing.",
  "PARTIALLY_IMPLEMENTED", ["service.agent_assignment","model.provider_routing_policy","model.task_execution_span"],
  "audit/08-IMPLEMENTATION_GAP_ANALYSIS.md section 3"),
 ("req.multiturn_tasks", "Multi-turn task conversation", "Requirement",
  "Persistent, multi-turn follow-up instructions on a task rather than one-shot execution.",
  "PARTIALLY_IMPLEMENTED", ["model.task_message","service.task_execution"],
  "audit/08-IMPLEMENTATION_GAP_ANALYSIS.md section 4"),
 ("req.plan_approval", "Plan approval before execution", "Requirement",
  "A planning phase with human approval before an agent executes.",
  "PLANNED", ["model.approval"],
  "audit/08-IMPLEMENTATION_GAP_ANALYSIS.md section 5"),
 ("req.quality_scanning", "Quality / security scanning per task", "Requirement",
  "Linter/SAST results surfaced per task in the code-review workspace.",
  "PLANNED", ["fe.code_review_stub"],
  "audit/08-IMPLEMENTATION_GAP_ANALYSIS.md section 7"),
 ("req.review_comments", "File/line-level review comments", "Requirement",
  "Reviewer-agent persona and structured review comments on a diff.",
  "IMPLEMENTED", ["model.review_comment"],
  "audit/08-IMPLEMENTATION_GAP_ANALYSIS.md section 8 (model now exists; reviewer-agent persona still PLANNED)"),
 ("req.repo_graph_depth", "Full repository/engineering knowledge graph", "Requirement",
  "Repos, branches, commits, files, classes, functions, imports, API endpoints, DB models, tests, docs, "
  "with rich typed relationships and schema constraints.",
  "PARTIALLY_IMPLEMENTED", ["service.knowledge_graph","service.code_ingestion","db.neo4j"],
  "audit/08-IMPLEMENTATION_GAP_ANALYSIS.md section 11"),
 ("req.repo_graph_git_integration", "Knowledge graph built from connected Git repos, incrementally", "Requirement",
  "Graph ingestion should use the platform's real Git connection, not an arbitrary local path, and "
  "update incrementally on commit with snapshot pinning.",
  "PLANNED", ["service.knowledge_graph","service.git_sync"],
  "audit/08-IMPLEMENTATION_GAP_ANALYSIS.md section 12"),
 ("req.graph_access_control", "Dedicated Graph Access Service", "Requirement",
  "A mandatory access-control module all graph operations pass through, deriving scope from identity.",
  "IMPLEMENTED", ["service.graph_access"],
  "audit/08-IMPLEMENTATION_GAP_ANALYSIS.md section 13 (implemented since the cited audit; P0 item resolved)"),
 ("req.graph_agent_retrieval", "Graph-powered coding-agent retrieval", "Requirement",
  "Agents query the repository knowledge graph for context during execution (symbol lookup, impact "
  "analysis, test discovery).",
  "PARTIALLY_IMPLEMENTED", ["service.knowledge_context"],
  "audit/08-IMPLEMENTATION_GAP_ANALYSIS.md section 14"),
 ("req.rag_capability", "Document RAG capability", "Requirement",
  "Ingestion, chunking, embedding, vector storage, retrieval, source citations for document knowledge.",
  "IMPLEMENTED", ["ai.rag_pipeline"],
  "audit/08-IMPLEMENTATION_GAP_ANALYSIS.md section 15 (implemented since the cited audit)"),
 ("req.sandbox_consistency", "Consistent sandbox isolation for every execution", "Requirement",
  "All coding-agent executions should be Docker-isolated, not only the dedicated sandbox adapter.",
  "PARTIALLY_IMPLEMENTED", ["ai.docker_sandbox_adapter","limitation.cli_runtimes_unsandboxed"],
  "audit/08-IMPLEMENTATION_GAP_ANALYSIS.md section 17"),
]
for rid, name, typ, desc, status, related, cite in gap_items:
    N(rid, name, typ, "engineering_knowledge", desc, status=status, confidence=0.85, evidence=[cite])
    for rel in related:
        E(rid, rel, "IMPLEMENTS" if typ=="Requirement" else "RELATED_TO",
          f"{rel.split('.')[1]} is the current implementation surface for this requirement.")

N("tradeoff.sqlite_vs_two_stores", "Two separate databases (Postgres + Neo4j) instead of one", "TradeOff", "engineering_knowledge",
  "Relational data (users/projects/tasks) lives in Postgres; graph-shaped data lives in Neo4j, "
  "duplicating some entities (Task, Workflow, Connection) as graph nodes synced from Postgres.",
  confidence=0.75, evidence=["backend/app/services/knowledge_graph.py (sync_project mirrors Postgres entities into Neo4j)"])
E("db.neo4j", "tradeoff.sqlite_vs_two_stores", "HAS_TRADEOFF", "Graph store duplicates a slice of Postgres entities rather than deriving the graph from Postgres live.")
E("db.postgres", "tradeoff.sqlite_vs_two_stores", "HAS_TRADEOFF", "Postgres remains source of truth; Neo4j is a synced, sometimes-stale projection.")

N("tradeoff.local_cli_vs_api_adapters", "Local CLI adapters vs. direct provider API adapters", "TradeOff", "engineering_knowledge",
  "Claude Code/Codex/Gemini CLI/Qwen wrap installed local CLIs via subprocess (full agentic tool use, "
  "but unsandboxed by default); Ollama is a direct HTTP API adapter (easier to isolate, narrower capability).",
  confidence=0.8, evidence=["backend/app/services/agent_runtime/adapters.py"])
for pid in ["ai.claude_code","ai.codex","ai.gemini_cli","ai.qwen_cli","ai.ollama"]:
    E(pid, "tradeoff.local_cli_vs_api_adapters", "HAS_TRADEOFF", "This adapter sits on one side of the CLI-vs-API tradeoff.")

# ---------------------------------------------------------------------------
# L. INTERVIEW TOPICS
# ---------------------------------------------------------------------------
interview_topics = [
 ("interview.project_design", "Project & Product Design", ["project.software-factory","req.agent_orchestration","req.plan_approval"]),
 ("interview.architecture", "System Architecture", ["sub.backend","sub.frontend","backend.main","service.agent_runtime_base"]),
 ("interview.backend", "Backend Engineering", ["service.task_execution","service.workflow_execution","service.git_worktree","service.repository_intelligence"]),
 ("interview.frontend", "Frontend Engineering", ["fe.task_workspace","fe.repository_intelligence_ui","frontend.auth_core","debt.mock_data_service"]),
 ("interview.databases", "Data Modeling & Databases", ["db.postgres","db.neo4j","tradeoff.sqlite_vs_two_stores","data.vector_store"]),
 ("interview.ai_ml", "AI / ML & Agent Orchestration", ["service.agent_runtime_adapters","ai.rag_pipeline","tradeoff.local_cli_vs_api_adapters","req.graph_agent_retrieval"]),
 ("interview.security", "Security & Governance", ["security.rbac","security.dev_login_backdoor","security.prompt_injection_gap","core.crypto","req.graph_access_control"]),
 ("interview.performance", "Performance", ["service.repository_intelligence","service.knowledge_context","ai.embedding_model"]),
 ("interview.scalability", "Scalability", ["core.rate_limit","db.neo4j","tradeoff.sqlite_vs_two_stores"]),
 ("interview.reliability", "Reliability & Testing", ["test.test_tasks","test.test_workflows","test.no_frontend_tests","service.safety"]),
 ("interview.deployment", "Deployment & Infra", ["infra.docker_compose","infra.alembic","infra.ci"]),
 ("interview.tradeoffs", "Engineering Trade-offs", ["tradeoff.sqlite_vs_two_stores","tradeoff.local_cli_vs_api_adapters","decision.git_provider_scope","decision.rag_architecture_doc_open"]),
]
for tid, name, related in interview_topics:
    N(tid, name, "InterviewTopic", "engineering_knowledge",
      f"Interview-prep grouping: {name}.", confidence=0.8)
    for rel in related:
        E(tid, rel, "RELATED_TO", f"{name} interview prep references {rel}.")

# ---------------------------------------------------------------------------
# Validate and write
# ---------------------------------------------------------------------------
node_index = {n["id"] for n in nodes}
missing = []
for e in edges:
    if e["source"] not in node_index: missing.append((e["id"], "source", e["source"]))
    if e["target"] not in node_index: missing.append((e["id"], "target", e["target"]))
if missing:
    print("MISSING REFERENCES:", missing[:50], file=sys.stderr)
    sys.exit(1)

graph = {
    "schema_version": "1.0.0",
    "graph_name": "Software Factory Project Knowledge Graph",
    "generated_from": "repository audit (source code + backend/tests + audit/*.md + Architecture Decision Log)",
    "nodes": nodes,
    "edges": edges
}
with open(sys.argv[1], "w", encoding="utf-8") as f:
    json.dump(graph, f, indent=2)

print(f"OK: {len(nodes)} nodes, {len(edges)} edges")

# Interview Knowledge Map

Each topic below is an `InterviewTopic` node in `data/project_graph.json` (`interview.*`), linked by
`RELATED_TO` edges to the graph nodes that ground it. Use the explorer's "Interview Preparation View" to
click into these live; the summaries below are the same information as plain text.

## Project & Product Design (`interview.project_design`)
- What is Software Factory, and what problem does it solve? → `project.software-factory`
- Why does the product vision call for a Supervisor/Planner/Agent-Registry architecture, and why isn't it
  built yet? → `req.agent_orchestration` (PLANNED)
- Why gate execution behind a plan-approval step, and what's missing today? → `req.plan_approval` (PLANNED)

## System Architecture (`interview.architecture`)
- Backend vs. frontend split, and how they communicate (REST + WebSocket + SSE). → `sub.backend`,
  `sub.frontend`, `backend.main`
- Why one common adapter interface for 7 different agent runtimes? → `service.agent_runtime_base`
- Why two databases (Postgres + Neo4j) instead of one? → `tradeoff.sqlite_vs_two_stores`

## Backend Engineering (`interview.backend`)
- Walk through a task execution end-to-end. → `service.task_execution`
- How does workflow execution handle step dependencies and retries? → `service.workflow_execution`
- How are per-task git worktrees created, resumed, and cleaned up? → `service.git_worktree`
- What does the repository-intelligence service actually compute (Louvain communities, impact analysis)?
  → `service.repository_intelligence`

## Frontend Engineering (`interview.frontend`)
- What does the Task Workspace feature actually wire up vs. what's still mocked? → `fe.task_workspace`
- The Repository Intelligence UI is the largest frontend feature (1240 lines) — what does it render?
  → `fe.repository_intelligence_ui`
- How is auth threaded through the app (guard + interceptor)? → `frontend.auth_core`
- Where is `MockDataService` still load-bearing, and why does that matter for a demo? →
  `debt.mock_data_service`

## Data Modeling & Databases (`interview.databases`)
- Why pgvector instead of a dedicated vector database? → `db.postgres`, `data.vector_store`
- What's actually stored in Neo4j today, and why was a live check needed to know it's empty? → `db.neo4j`
- Trade-off of syncing a Postgres subset into Neo4j vs. deriving the graph live. →
  `tradeoff.sqlite_vs_two_stores`

## AI / ML & Agent Orchestration (`interview.ai_ml`)
- Compare the 5 agent-runtime adapters: local CLI vs. direct API, and the isolation trade-off. →
  `service.agent_runtime_adapters`, `tradeoff.local_cli_vs_api_adapters`
- Walk through the RAG pipeline end-to-end (ingest → chunk → embed → store → retrieve). →
  `ai.rag_pipeline`
- What would "graph-powered coding-agent retrieval" require that doesn't exist yet? →
  `req.graph_agent_retrieval`

## Security & Governance (`interview.security`)
- How is RBAC enforced across 12+ routers, and how was it verified (not just documented)? →
  `security.rbac`
- What is the dev-login backdoor, and what two independent guards close it in non-local environments? →
  `security.dev_login_backdoor`
- Why is "no prompt-injection-specific control" a defensible statement, and what does `service.safety`
  actually do instead? → `security.prompt_injection_gap`
- Why does the Graph Access Service matter for multi-tenancy? → `req.graph_access_control`

## Performance (`interview.performance`)
- What is Louvain community detection doing inside repository intelligence, and why? →
  `service.repository_intelligence`
- Where could building the agent's knowledge-context block become a latency bottleneck? →
  `service.knowledge_context`

## Scalability (`interview.scalability`)
- Why is the rate limiter explicitly single-process, and what would multi-worker deployment require? →
  `core.rate_limit`
- What's the capacity story for an empty-by-default Neo4j graph with no constraints/indexes? → `db.neo4j`

## Reliability & Testing (`interview.reliability`)
- Which backend services have dedicated pytest coverage, and which don't (and why that's a real gap, not
  just a formality)? → `test.test_tasks`, `test.test_workflows`
- Why is "no frontend unit tests confirmed" worth raising even though vitest is configured? →
  `test.no_frontend_tests`

## Deployment & Infra (`interview.deployment`)
- Why are the Docker Compose host ports deliberately non-default (8020, 4300, 5433, 7475/7688)? →
  `infra.docker_compose`
- Why does the backend container run `alembic upgrade head` before `uvicorn`? → `infra.alembic`
- Why is "no CI pipeline" a fair, verifiable claim rather than an assumption? → `infra.ci`

## Engineering Trade-offs (`interview.tradeoffs`)
- Two-database trade-off. → `tradeoff.sqlite_vs_two_stores`
- Local-CLI vs. direct-API adapter trade-off. → `tradeoff.local_cli_vs_api_adapters`
- Why GitHub-only for Git providers today, and what's the stated plan? → `decision.git_provider_scope`
- Why was the RAG retrieval architecture (graph/keyword/vector mix) an open question before it was built?
  → `decision.rag_architecture_doc_open`

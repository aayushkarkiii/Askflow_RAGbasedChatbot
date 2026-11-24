---
name: codebase-explorer
description: Repository discovery, technology stack cataloging, execution flow tracing, existing feature analysis, dependency mapping, and architectural reconnaissance.
---

# codebase-explorer

The `codebase-explorer` skill guides Phase 2 (Discovery) of the Lean Software Engineering System. It performs rapid, targeted reconnaissance of an existing repository to understand its architecture, tech stack, data flows, and constraints before any code is modified.

---

## When to Use This Skill

Activate this skill when:
- Arriving in a new or unfamiliar repository.
- Investigating how an existing feature, endpoint, or pipeline is implemented.
- Tracing data flow or request lifecycles across frontend, backend, and persistence layers.
- Auditing dependencies, package configs, and environment requirements.
- Identifying existing technical debt, incomplete implementations, or undocumented constraints prior to refactoring.

Do not use this skill to write code (use `implementation-engineer`), run test suites (use `quality-engineer`), or design new architecture from scratch (use `architecture-designer`).

---

## Core Reconnaissance Principles

1. **Targeted Inspection over Full Scans**: Never read the entire repository line-by-line. Use file listings, config files, and targeted pattern searches.
2. **Follow the Entry Points**: Start from runtime entry points (e.g., `main.py`, `app.py`, `index.ts`, router definitions) and trace execution paths inward.
3. **Inspect the Config First**: Dependency manifests (`pyproject.toml`, `package.json`, `Cargo.toml`) and environment configs (`.env.example`, `docker-compose.yml`) reveal the true stack in seconds.
4. **Verify, Don't Guess**: Check actual file contents and exports rather than assuming standard boilerplate conventions are followed.

---

## Step-by-Step Reconnaissance Procedure

### 1. High-Level Repository Survey
- List top-level directory structure and identify project layout (e.g., modular monolith, clean architecture, frontend/backend monorepo).
- Read primary project documentation: `README.md`, `ARCHITECTURE.md`, `CONTRIBUTING.md`.
- Inspect version control status (`git status`, recent commits) to know current branch state and uncommitted edits.

### 2. Tech Stack & Dependency Mapping
- Inspect dependency files:
  - Python: `pyproject.toml`, `requirements.txt`, `Pipfile`, `uv.lock`
  - JavaScript/TypeScript: `package.json`, `pnpm-lock.yaml`, `bun.lockb`
  - Go, Rust, Java, etc.
- Catalog core frameworks (e.g., FastAPI, Next.js, Django, Express), database drivers/ORMs (SQLAlchemy, Prisma, FAISS, psycopg), and external clients (OpenAI, Gemini SDK, Anthropic).
- Check environment variables and configurations in `.env.example`, `config.py`, or config schemas.

### 3. Runtime Entry Point & Route Discovery
- Locate the primary application bootstrap files:
  - Web applications: FastAPI/Flask/Express app instantiation, router registrations.
  - Background workers / CLI: Celery tasks, cron jobs, CLI entry points (`click`, `argparse`).
  - ML/RAG pipelines: ingestion scripts, embedding indexing routines, retrieval query pipelines.
- Build a map of active endpoints, CLI commands, and message listeners.

### 4. Data Flow & Execution Tracing
- Pick a representative user action (e.g., "user submits a query" or "user uploads a PDF"):
  1. Entry router / controller (input parsing, schema validation).
  2. Service / business logic layer (orchestration, business rules).
  3. External service / model interaction (LLM API call, embedding calculation).
  4. Persistence / retrieval layer (SQL query, vector similarity search).
  5. Response transformation and error handling.
- Note any asynchronous queues, thread pools, or caching mechanisms.

### 5. Health Check & Technical Debt Assessment
- Check existing test suites and fixtures (`tests/`, `pytest.ini`, test configurations).
- Search for flags of incomplete or fragile code:
  - `TODO`, `FIXME`, `HACK`, `XXX` comments.
  - Hardcoded configuration values, fallback credentials, magic numbers.
  - Silent exception swallowing (`except: pass`, empty `catch` blocks).
  - Outdated or deprecated dependencies.

---

## Deliverable Format

When completing exploration, provide a clear **Codebase Reconnaissance Report**:

```markdown
# Codebase Reconnaissance: [Repository / Component]

## 1. Project Overview & Architecture
- **Type:** [e.g., Single-process FastAPI + RAG, React SPA + Node backend]
- **Key Directories:**
  - `app/api/`: HTTP routes and endpoints
  - `app/services/`: Business logic and RAG pipelines
  - `app/core/`: Configuration, logging, vector store

## 2. Technology Stack & Dependencies
- **Runtime & Language:** Python 3.12 / Node 20
- **Frameworks:** FastAPI, Uvicorn, Pydantic
- **Data / Storage:** FAISS vector index, in-memory state
- **External APIs:** Gemini 2.5 Flash, SentenceTransformers
- **Package Manager:** `uv`

## 3. Key Execution Flows
1. **[Flow Name, e.g. Query RAG Flow]:**
   `POST /query` -> `api/routes.py` -> `services/rag.py:answer_query()` -> `core/vector_store.py:search()` -> Gemini API -> JSON response.

## 4. Current State & Technical Debt
- **Working Features:** ...
- **Incomplete / Fragile Areas:** ...
- **Existing Test Coverage:** ...

## 5. Handoff
- Ready for `architecture-designer` (for refactoring/expansion) or `implementation-engineer` (for targeted fixes/features).
```

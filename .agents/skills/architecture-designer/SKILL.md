---
name: architecture-designer
description: System architecture design, design patterns, database schemas, API contracts, system integrations, scalability planning, and architectural decision records (ADRs).
---

# architecture-designer

The `architecture-designer` skill guides Phase 3 (Architecture) of the Lean Software Engineering System. It translates product requirements and existing codebase realities into robust, simple, scalable, and maintainable technical designs.

---

## When to Use This Skill

Activate this skill when:
- Designing the structural foundation for a new system, service, or major feature.
- Defining or updating database schemas, data models, or vector index layouts.
- Designing API contracts (REST endpoints, GraphQL schemas, WebSocket protocols, event payloads).
- Selecting technology options, libraries, or architectural design patterns.
- Planning third-party integrations (LLM providers, external databases, cloud services).
- Evaluating system trade-offs (latency vs cost, consistency vs availability, simplicity vs flexibility).

Do not use this skill for raw code writing (use `implementation-engineer`) or initial roadmap breakdown (use `project-planner`).

---

## Core Architectural Principles

1. **Radical Simplicity**: The best architecture is the simplest one that solves the current problem while leaving clean upgrade paths. Reject microservices, event meshes, and distributed caches unless concrete scale demands them.
2. **Modular Boundaries**: Decouple business logic from external frameworks, databases, and third-party APIs. Use dependency injection, interface abstractions, and repository patterns where they add real testability.
3. **Explicit Typed Contracts**: Validate at the edges. Use typed schemas (e.g., Pydantic, Zod, Protobuf, JSON Schema) for all inputs, outputs, and internal message passing.
4. **Document Decisions (ADRs)**: Capture the "why", not just the "what". Document alternatives rejected and trade-offs accepted.

---

## Step-by-Step Architectural Design Procedure

### 1. Requirements & Boundary Analysis
- Revisit requirements from `project-planner` and findings from `codebase-explorer`.
- Identify system actors, external systems, and throughput/latency requirements.
- Define system boundaries: What lives in this service? What is delegated externally?

### 2. Component & Modular Architecture
- Structure components with high cohesion and low coupling:
  - **Interface / Transport Layer**: HTTP routers, CLI commands, WebSocket handlers.
  - **Service / Application Layer**: Domain logic, workflow orchestration, RAG / agent pipelines.
  - **Data / Infrastructure Layer**: Database repositories, vector stores, API clients, storage adapters.
- Use Mermaid diagrams to illustrate component relationships and data flows.

### 3. Data Modeling & Storage Design
- Design data structures according to access patterns:
  - **Relational / Document Schemas**: Tables, collections, primary/foreign keys, indexes, constraints.
  - **Vector Storage**: Embedding model dimensions, index type (Flat, HNSW, IVF), distance metric (Cosine, Inner Product, L2), metadata schema.
  - **State & Session Storage**: In-memory vs persistent, session lifecycles, TTLs, cleanup strategies.
- Design database migration and schema evolution strategies.

### 4. API & Interface Contract Design
- Define clean, RESTful or RPC contracts:
  - Endpoint path, HTTP method, query/path parameters.
  - Request body schemas (with strict types and validations).
  - Response body schemas for both successful operations (2xx) and standard error models (4xx, 5xx).
  - Rate limiting, authentication schemes (Bearer JWT, API Keys), and idempotency keys.

### 5. Security & Failure-Mode Design
- Design defense in depth:
  - Input sanitization boundaries (SQL injection, prompt injection, XSS, SSRF).
  - Authentication and authorization enforcement points.
  - Timeout budgets, retry policies (exponential backoff with jitter), circuit breakers, and fallbacks.
  - Sensitive data isolation and secret configuration.

### 6. Architectural Decision Records (ADR)
- For every non-trivial technical decision, record an ADR:
  ```markdown
  ### ADR-[Number]: [Decision Title]
  - **Status:** Proposed / Accepted / Superseded
  - **Context:** What problem or challenge required this decision?
  - **Decision:** What was chosen and why?
  - **Consequences:** Positive outcomes and accepted trade-offs.
  - **Alternatives Considered:** What other options were evaluated and why were they rejected?
  ```

---

## Deliverable Format

Produce a structured **System Architecture Specification**:

```markdown
# Architecture Specification: [System / Subsystem]

## 1. System Overview & Component Diagram
```mermaid
graph TD
    Client[Web Client] --> API[FastAPI Gateway]
    API --> Service[RAG Service]
    Service --> Embed[Embedding Model]
    Service --> VectorDB[(FAISS Index)]
    Service --> LLM[Gemini API]
```

## 2. Data Models & Schemas
```python
class QueryRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=1000)
    top_k: int = Field(default=3, ge=1, le=10)
```

## 3. API Contracts
- `POST /api/v1/search`: Accepts `QueryRequest`, returns `QueryResponse`.
- Error Handling: Standardized JSON `{ error: { code, message, details } }`.

## 4. Key Architectural Decisions (ADRs)
- **ADR-001:** Use FAISS In-Memory Index over Distributed Vector DB for MVP.
  - *Context:* MVP requires single-process zero-ops deployment.
  - *Consequence:* High performance, low cost; limited to single-node memory.

## 5. Handoff
- Transition to `implementation-engineer` for incremental development.
```

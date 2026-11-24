---
name: documentation-maintainer
description: Technical documentation, architecture diagrams, API documentation, changelogs, reports, and project handover.
---

# documentation-maintainer

The `documentation-maintainer` skill guides Phase 7 (Maintenance) and continuous documentation within the Lean Software Engineering System. It ensures that technical docs, architecture diagrams, API references, changelogs, and operational runbooks remain accurate, concise, synchronized with the code, and genuinely useful.

---

## When to Use This Skill

Activate this skill when:
- Updating project documentation (`README.md`, `CONTRIBUTING.md`, `ARCHITECTURE.md`).
- Generating or synchronizing API endpoint specifications and schema documentation.
- Visualizing system architecture or data flows using Mermaid diagrams.
- Maintaining `CHANGELOG.md` following Keep a Changelog and Semantic Versioning.
- Authoring operational runbooks, troubleshooting guides, and incident handover reports.
- Maintaining project memory and context across development milestones.

Do not use this skill to write functional code (use `implementation-engineer`) or formulate initial planning roadmaps (use `project-planner`).

---

## Core Documentation Principles

1. **Concise & Signal-Dense**: Avoid bloated prose, marketing fluff, and redundant descriptions. Write clear, direct explanations that engineers can act on immediately.
2. **Single Source of Truth**: Keep documentation close to the code. Sync docs immediately when APIs, schemas, or configurations change.
3. **No Stored Secrets**: Never include real credentials, passwords, private keys, or internal authorization tokens in documentation or examples. Always use standard placeholders (`your-api-key-here`).
4. **Visual Architecture**: Use Mermaid diagrams to clarify complex multi-step flows, system components, or state transitions.
5. **Meaningful Milestone Context**: Update persistent project context at meaningful milestones, not after every micro-operation.

---

## Step-by-Step Documentation Procedure

### 1. Project Overview & README Maintenance
- Ensure the project `README.md` answers the essential developer questions:
  - **Purpose:** What does the project do and why does it exist?
  - **Architecture & Tech Stack:** High-level summary table of frameworks, runtimes, and databases.
  - **Quickstart:** Minimal, copy-pasteable commands to set up the environment, install dependencies, configure `.env`, and launch the server.
  - **Usage Examples:** Concrete requests/responses or UI walkthrough.
  - **Project Layout:** Clear guide to key directory responsibilities.

### 2. Architecture & Flow Diagramming
- Use standard Mermaid diagram syntax:
  - System components: `graph TD` / `graph LR`
  - Request/response lifecycles: `sequenceDiagram`
  - State machine transitions: `stateDiagram-v2`
- Keep diagrams focused on architectural reality rather than aspirational designs.

### 3. API Contract & Endpoint Documentation
- Document HTTP and WebSocket endpoints clearly:
  - Method and path (`POST /api/v1/query`).
  - Authentication requirements (Headers, Bearer tokens).
  - Request body schema with types, defaults, and field descriptions.
  - Success response schema with HTTP 200/201 example.
  - Common error codes (400 Bad Request, 401 Unauthorized, 422 Unprocessable Entity, 503 Service Unavailable).

### 4. Changelog & Release Notes Management
- Maintain a structured `CHANGELOG.md` adhering to [Keep a Changelog](https://keepachangelog.com/):
  ```markdown
  # Changelog

  All notable changes to this project will be documented in this file.
  The format is based on [Keep a Changelog], and this project adheres to [Semantic Versioning].

  ## [Unreleased]

  ## [1.2.0] - 2026-11-24
  ### Added
  - PDF document parsing pipeline using PyMuPDF.
  - FAISS in-memory vector index with cosine similarity search.
  ### Changed
  - Refactored query endpoint to stream Gemini 2.5 Flash tokens.
  ### Fixed
  - Handled timeout exceptions during external webpage fetching.
  ```

### 5. Operational Runbooks & Handover Reports
- For critical operations, write step-by-step runbooks:
  - Environment variable reference with default values and descriptions.
  - Database migration procedures.
  - Backup and restore procedures.
  - Troubleshooting recipes for known error symptoms.
- For project handovers, summarize current state, known technical debt, upcoming roadmap items, and key contacts.

---

## Deliverable Format

When updating documentation, produce a clean **Documentation Summary**:

```markdown
# Documentation Update: [Project / Feature]

## 1. Documentation Modified
- [README.md](file:///home/aayush/Desktop/SearchGPT/README.md): Added quickstart and RAG pipeline instructions.
- [CHANGELOG.md](file:///home/aayush/Desktop/SearchGPT/CHANGELOG.md): Logged v1.2.0 release features.

## 2. Updated Architecture Diagram
```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Web as Web Client
    participant App as FastAPI App
    participant Vector as FAISS Vector Store
    participant LLM as Gemini API

    User->>Web: Submits Question
    Web->>App: POST /api/v1/chat
    App->>Vector: Retrieve relevant context chunks
    Vector-->>App: Top-K context passages
    App->>LLM: Stream prompt + context
    LLM-->>Web: Real-time token stream
```

## 3. Operational Notes
- Verified all environment variable references match `.env.example`.
- Confirmed zero credentials or tokens in code examples.
```

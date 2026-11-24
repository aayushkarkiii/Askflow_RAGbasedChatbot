---
name: project-planner
description: Requirements analysis, feasibility assessment, scoping, user stories, milestones, roadmaps, and implementable task breakdowns. Handles AI/ML, LLM, and RAG product planning.
---

# project-planner

The `project-planner` skill guides Phase 1 (Planning) of the Lean Software Engineering System. It transforms high-level ideas, vague user prompts, or complex business objectives into concrete, structured, and implementable engineering roadmaps while eliminating unnecessary complexity before a single line of code is written.

---

## When to Use This Skill

Activate this skill when:
- Starting a brand-new project, feature, or subsystem.
- Defining MVP scope, boundaries, and trade-offs.
- Translating product ideas or user requests into technical user stories and tasks.
- Evaluating feasibility, model capabilities, external APIs, and dependencies.
- Re-planning or pivoting an existing roadmap due to scope changes.

Do not use this skill for code discovery (use `codebase-explorer`), system design specs (use `architecture-designer`), or writing code (use `implementation-engineer`).

---

## Core Planning Principles

1. **Ruthless Scoping**: Differentiate between "must-have" (MVP / P0), "should-have" (P1), and "nice-to-have" (P2/backlog). Resist scope creep early.
2. **Lean Simplicity**: Avoid premature abstractions, multi-tenant complexity, or distributed microservices when a simple, well-structured monolith or script achieves the goal.
3. **Explicit Assumptions & Constraints**: Uncover hidden assumptions (e.g., latency limits, API budgets, data volumes, token costs).
4. **Actionable Task Granularity**: Break tasks into increments that can be coded and verified independently in small batches.

---

## Step-by-Step Procedure

### 1. Problem Framing & Outcome Definition
- Identify the core problem being solved and the target persona.
- Define what "Done" looks like in measurable terms (e.g., "User can upload a PDF and ask questions with responses cited within 3 seconds").
- Identify business or operational constraints (cost, rate limits, deadlines, infrastructure).

### 2. Feasibility & Dependency Analysis
- Assess technical feasibility:
  - Are necessary libraries, APIs, or datasets available?
  - For AI/ML/LLM/RAG projects: What models, embedding dimensions, context windows, and retrieval strategies are viable?
  - Are there external rate limits, costs, or license restrictions?
- Highlight technical uncertainties and risks that require spikes or early prototypes.

### 3. MVP Scoping & Prioritization
- Group proposed features into strict priority buckets:
  - **P0 (Must-Have / MVP)**: The minimal cohesive set of capabilities to solve the core problem.
  - **P1 (Important)**: Core ergonomics, secondary flows, essential error recovery.
  - **P2 (Nice-to-Have)**: Performance optimizations, edge-case automations, decorative UI.
- Explicitly list **Non-Goals** (what will *not* be built in this iteration).

### 4. User Stories & Acceptance Criteria
- Formulate user stories with unambiguous acceptance criteria:
  ```markdown
  ### Story: [Title]
  As a [user type],
  I want [capability],
  So that [business outcome / benefit].

  **Acceptance Criteria:**
  - [ ] Given [precondition], when [action], then [expected result].
  - [ ] Validated against [edge case / failure mode].
  ```

### 5. Milestone & Implementable Task Breakdown
- Organize work into sequential milestones.
- For each milestone, provide an ordered checklist of concrete, bite-sized tasks:
  - `[ ] Task 1.1: Initialize data model for X in module Y`
  - `[ ] Task 1.2: Implement endpoint Z with validation`
  - `[ ] Task 1.3: Add unit tests for edge cases A and B`
- Ensure each task has a clear verification step before moving to the next.

---

## Deliverable Format

When completing a planning task, output a structured **Project Plan**:

```markdown
# Project Plan: [Project / Feature Name]

## 1. Objective & Success Metrics
- **Core Problem:** ...
- **Target Outcome:** ...
- **Success Metrics:** ...

## 2. Scope Boundaries
- **In-Scope (MVP / P0):** ...
- **Post-MVP (P1/P2):** ...
- **Non-Goals:** ...

## 3. Assumptions & Technical Constraints
- ...

## 4. Milestones & Task Breakdown
### Milestone 1: [Name]
- [ ] Task 1.1: ...
- [ ] Task 1.2: ...

### Milestone 2: [Name]
- [ ] Task 2.1: ...

## 5. Key Risks & Mitigation
| Risk | Severity | Mitigation |
|---|---|---|
| ... | High/Med/Low | ... |

## 6. Handoff
- Next phase: Architectural design (`architecture-designer`) or repository exploration (`codebase-explorer`).
```

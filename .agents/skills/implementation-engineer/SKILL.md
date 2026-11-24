---
name: implementation-engineer
description: Feature development, bug fixing, refactoring, service integrations, and code review. Implements robust, production-grade code following existing conventions.
---

# implementation-engineer

The `implementation-engineer` skill guides Phase 4 (Development) of the Lean Software Engineering System. It turns plans and architectural designs into working, clean, production-grade code while upholding safety, maintainability, performance, and defensive error handling.

---

## When to Use This Skill

Activate this skill when:
- Writing new features, services, or modules.
- Fixing bugs, regressions, or edge-case handling.
- Refactoring existing code to improve maintainability or performance.
- Integrating third-party APIs, SDKs, or databases.
- Performing code reviews and ensuring code conforms to project conventions.

Do not use this skill to run test suites without writing/editing code (use `quality-engineer`), perform full security penetration reviews (use `security-auditor`), or configure deployment infrastructure (use `release-engineer`).

---

## Core Engineering Principles

1. **Vibe Coding with Strict Discipline**: Move fast, but never assume generated or AI-assisted code is correct. Scrutinize every line, import, logic branch, and type annotation.
2. **Preserve User Code & Working Functionality**: Respect existing conventions, structure, and user modifications. Never overwrite or re-format unrelated files.
3. **Small, Atomic Changes**: Make focused, incremental modifications. Avoid massive multi-file rewrites when a small surgical update accomplishes the task.
4. **Defensive Coding by Default**:
   - Validate inputs early at boundaries.
   - Never swallow exceptions silently.
   - Use structured error logging with context.
   - Handle timeouts, empty lists, `None`/null values, and network disconnects.
5. **Write Tests Alongside Code**: Ensure every new feature or bug fix is accompanied by corresponding unit or integration tests.

---

## Step-by-Step Implementation Procedure

### 1. Pre-Change Check & Context Verification
- Check repository status:
  - Run `git status` to verify the working directory is clean or understand pending user edits.
  - Review the architecture contract from `architecture-designer`.
- Communicate before significant changes:
  - **Objective:** What is being built or fixed?
  - **Affected Files:** Specific paths to be created or edited.
  - **Approach:** How the implementation will work.
  - **Risks:** Potential side effects or dependencies.

### 2. Implementation Execution
- **Follow Existing Patterns:**
  - Mirror existing naming schemes, directory layouts, and typing conventions.
  - Use project dependency managers (`uv`, `npm`, `poetry`, `pnpm`).
- **Reuse Existing Utilities:**
  - Check for existing helper functions, database sessions, logging setups, or config singletons before writing duplicates.
- **Implement Boundary Validations:**
  - Define input schemas (Pydantic models, Zod schemas, data classes).
  - Enforce bounds, types, and required fields.
- **Implement Robust Error Handling:**
  ```python
  try:
      result = await client.generate(prompt)
  except APIError as exc:
      logger.error("LLM generation failed for prompt: %s", exc, extra={"query": query})
      raise ServiceUnavailableError("Failed to communicate with AI provider") from exc
  ```

### 3. Authoring or Updating Tests
- For every new feature: Add unit tests validating expected behavior and boundary conditions.
- For every bug fix: Add a regression test that fails without the fix and passes with it.
- Keep tests fast, isolated, and deterministic.

### 4. Self-Review & Clean-Up
- Verify there are no leftover debug statements (`print()`, `console.log()`), temporary hardcoded credentials, or commented-out dead code.
- Check that type checkers and linters pass (`ruff check`, `mypy`, `eslint`).

### 5. Post-Change Communication
- Summarize what was completed:
  - **What changed:** Clear, concise summary of logic implemented.
  - **Files modified:** Markdown file links.
  - **Validation status:** Confirmation that tests are ready for `quality-engineer`.
  - **Next steps / Manual actions:** Required environment variables or dependencies.

---

## Handoff
- Transition to `quality-engineer` for thorough test execution, verification, and regression analysis.
- Transition to `security-auditor` for secret and vulnerability inspection.

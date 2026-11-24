---
name: quality-engineer
description: Automated and manual testing, debugging, regression analysis, feature verification, performance benchmarking, and code quality audits.
---

# quality-engineer

The `quality-engineer` skill guides Phase 5 (Verification) of the Lean Software Engineering System. It guarantees system correctness, reliability, and resilience by executing comprehensive testing strategies, diagnosing failures, verifying bug fixes, and enforcing rigorous code quality.

---

## When to Use This Skill

Activate this skill when:
- Verifying that an implemented feature satisfies all requirements and acceptance criteria.
- Debugging unexpected application failures, crashes, or test breakages.
- Designing or executing regression test suites after code refactoring.
- Benchmarking performance, latency, memory usage, or query speed.
- Running linters, static analyzers, and type-checkers to uphold code quality.

Do not use this skill to write new application features from scratch (use `implementation-engineer`) or perform security penetration audits (use `security-auditor`).

---

## Core Quality Principles

1. **Absolute Honesty**: Never fabricate test results, mock outputs, or coverage percentages. If a test fails, state the exact failure. If a scenario is unverified or cannot be executed in the environment, report it explicitly.
2. **Multi-Tiered Testing**: Apply the right level of testing for the problem:
   - **Unit Tests**: Fast, deterministic verification of individual functions, parsing, and algorithms.
   - **Integration Tests**: Verification of database repositories, vector stores, caching, and multi-service flows.
   - **API / Contract Tests**: Validation of HTTP endpoints, schemas, headers, status codes, and error responses.
   - **End-to-End Tests**: Critical path user flows from initial input to final response.
   - **Regression Tests**: Targeted tests asserting that fixed bugs do not recur.
   - **Performance Tests**: Latency, token consumption, throughput, and memory profiling.
3. **Root-Cause Isolation**: When a test fails, do not guess or randomly modify code. Reproduce minimally, examine stack traces and logs, and isolate the exact fault.

---

## Step-by-Step Verification Procedure

### 1. Test Strategy & Plan Identification
- Map the feature's acceptance criteria from `project-planner` to specific test cases:
  - Happy path (normal expected inputs and standard flows).
  - Boundary conditions (empty inputs, maximum lengths, min/max values).
  - Error and failure states (network timeouts, unavailable external models, invalid credentials).
  - Concurrency and idempotency (duplicate requests, simultaneous writes).

### 2. Test Execution
- Execute tests using the project's native test runner:
  - Python: `uv run pytest -v tests/`, `pytest -k test_rag`, `pytest --cov=app`
  - JavaScript / TypeScript: `npm test`, `pnpm test`, `npx vitest run`
  - Go: `go test -v ./...`
- Execute static analysis and linting:
  - Python: `uv run ruff check app/`, `uv run mypy app/`
  - JavaScript: `npx eslint .`, `npx tsc --noEmit`
- Execute live or integration checks via CLI tools (`curl`, `httpx`, test scripts) when automated suites are absent.

### 3. Systematic Debugging & Failure Triage
- If a failure occurs:
  1. Capture the exact traceback, exit code, and error log.
  2. Isolate the failing test case to a minimal reproduction command.
  3. Formulate a testable hypothesis regarding the cause (e.g., schema mismatch, off-by-one, unhandled `None`, race condition).
  4. Verify the hypothesis with targeted assertions or breakpoints.
  5. Coordinate with `implementation-engineer` to apply the fix, then re-run the exact test to confirm resolution.

### 4. Regression & Boundary Verification
- Re-run the broader test suite to ensure the changes did not introduce regressions elsewhere in the codebase.
- Verify edge cases specifically relevant to the project domain:
  - For AI/RAG: Empty search results, hallucinated format strings, long context truncation, non-English inputs.
  - For Web APIs: Malformed JSON, extra fields, SQL/script injection payloads, expired auth headers.

### 5. Quality & Performance Audit
- Check resource usage, execution time, and memory overhead.
- Identify potential bottlenecks (e.g., unindexed database lookups, sequential API calls that could be run concurrently).

---

## Deliverable Format

When concluding verification, output a structured **Quality & Verification Report**:

```markdown
# Quality & Verification Report: [Feature / Test Run]

## 1. Test Execution Summary
- **Test Command:** `uv run pytest tests/test_rag.py -v`
- **Result:** PASSED (14 passed, 0 failed in 1.42s)
- **Static Analysis:** `ruff check app/` passed with 0 warnings.
- **Type Checking:** `mypy app/` passed with 0 errors.

## 2. Verified Test Scenarios
| Scenario | Test Type | Status | Notes |
|---|---|---|---|
| PDF Text Extraction | Unit | PASS | Verified with sample PDF |
| Vector Ingestion & Search | Integration | PASS | Cosine similarity top_k=3 |
| Missing API Key Handling | API | PASS | Returns 503 with helpful message |
| Empty Query Validation | API | PASS | Returns 422 Unprocessable Entity |

## 3. Defects Identified & Resolved
- **Issue:** `AttributeError` when PDF contains scanned images without text layer.
- **Resolution:** Handled in `app/services/pdf.py:extract_text()` to return explicit error.

## 4. Untested Areas & Limitations
- Live Gemini API call mocked in unit tests; end-to-end quota consumption not load-tested.

## 5. Handoff
- System verified. Transition to `security-auditor` or `release-engineer`.
```

---
name: release-engineer
description: Git workflows, Docker containerization, CI/CD pipelines, infrastructure configuration, deployment strategies, health monitoring, rollback, and recovery.
---

# release-engineer

The `release-engineer` skill guides Phase 6 (Release and Deployment) of the Lean Software Engineering System. It oversees the build, packaging, infrastructure setup, CI/CD automation, zero-downtime deployment, post-release monitoring, and rollback procedures.

---

## When to Use This Skill

Activate this skill when:
- Packaging applications for production (Dockerfile, Docker Compose, systemd, serverless).
- Creating or updating CI/CD pipelines (GitHub Actions, GitLab CI, Cloud Build).
- Preparing release branches, tags, and semantic version updates.
- Verifying production configuration, environment variables, and secret injection.
- Formulating zero-downtime deployment workflows and automated rollback strategies.
- Performing post-deployment health verification and smoke tests.

Do not use this skill to write functional application code (use `implementation-engineer`) or perform initial testing (use `quality-engineer`).

---

## Core Release & Safety Principles

1. **Pre-Action Verification**: Always inspect `git status` and `git diff` before executing release commands.
2. **Strict Authorization for Destructive/Remote Actions**:
   - Never run `git push`, publish packages, or deploy to production without explicit confirmation.
   - Never execute destructive commands (`rm -rf`, force resets, database drops).
3. **Reproducible Builds**: All releases must build deterministically from pinned dependencies and lockfiles (`uv.lock`, `package-lock.json`).
4. **Observable Deployments**: Every deploy must include liveness/readiness probes and automated health checks.
5. **Always Have a Rollback Plan**: Never deploy without a verified procedure to revert to the previous working state within minutes.

---

## Step-by-Step Release Procedure

### 1. Build & Dependency Validation
- Verify that lockfiles are up to date and in sync with package manifests:
  - Python: `uv lock --check`
  - Node: `npm ci` (or `pnpm install --frozen-lockfile`)
- Compile or build production assets (e.g., Tailwind CSS compilation, frontend bundling, TypeScript compilation).
- Ensure that the application runs locally in production mode without development flags.

### 2. Containerization & Docker Hardening
- Author or audit `Dockerfile`:
  - **Multi-Stage Builds:** Separate build dependencies from minimal runtime environment.
  - **Minimal Base Image:** Use `python:3.12-slim`, `node:20-alpine`, or distroless.
  - **Non-Root User:** Explicitly create and switch to a non-privileged user:
    ```dockerfile
    RUN addgroup --system app && adduser --system --group app
    USER app
    ```
  - **Layer Caching:** Copy dependency files first, install packages, and copy application code last.
  - **Healthcheck Directive:** Define container healthchecks (`HEALTHCHECK --interval=30s --timeout=5s CMD curl -f http://localhost:8000/health || exit 1`).

### 3. CI/CD Pipeline Automation
- Configure automated workflows (e.g., `.github/workflows/ci.yml`):
  1. **Lint & Static Analysis:** Fast fail on syntax or lint errors.
  2. **Security & Dependency Audit:** Gitleaks, `pip-audit` / `npm audit`.
  3. **Automated Test Suite:** Unit and integration test execution.
  4. **Build & Push:** Container build, tagging with Git commit SHA and semantic version.
  5. **Deploy:** Automated staging deployment or gated production rollout.

### 4. Environment Variables & Secret Configuration
- Review configuration parity between development, staging, and production.
- Ensure all required environment variables are documented in `.env.example`.
- Verify secrets are injected securely via runtime environment variables, Google Secret Manager, AWS Secrets Manager, or GitHub Actions Secrets (never committed to code or baked into images).

### 5. Deployment & Rollback Strategy
- Formulate the release strategy:
  - **Rolling Update:** Gradually replace old instances with new ones.
  - **Blue/Green Deployment:** Stand up the new version in parallel; switch traffic upon successful health verification.
- Define unambiguous rollback triggers (e.g., 5xx error rate > 1%, health check failure, elevated latency).
- Document rollback execution:
  ```bash
  # Example container rollback command
  docker compose -f docker-compose.prod.yml down
  docker compose -f docker-compose.prod.yml up -d --build --scale app=1 <previous-image-tag>
  ```

### 6. Post-Deployment Verification & Smoke Testing
- Execute synthetic smoke tests against the live endpoint:
  - Verify `/health` or `/status` returns HTTP 200 with service status.
  - Execute a minimal end-to-end API call (e.g., sample query).
  - Inspect application logs for unhandled startup exceptions or connection pool failures.

---

## Deliverable Format

Provide a comprehensive **Release & Deployment Plan**:

```markdown
# Release & Deployment Plan: [Version / Release Tag]

## 1. Release Metadata
- **Version:** v1.2.0 (Semantic Version)
- **Commit SHA:** `a1b2c3d`
- **Release Objective:** Deploy PDF RAG pipeline and FAISS index persistence.

## 2. Pre-Release Checklist
- [x] All automated tests passing (`pytest`)
- [x] Security scan clean (zero leaked secrets, clean dependencies)
- [x] Dockerfile audited (multi-stage, non-root user `app`)
- [x] Required environment variables confirmed in `.env.example`

## 3. Deployment Procedure
```bash
# 1. Build and verify image
docker build -t searchgpt:v1.2.0 .
# 2. Deploy container
docker compose up -d
# 3. Verify health
curl -f http://localhost:8000/health
```

## 4. Rollback Plan
- **Rollback Trigger:** Health check failure or error rate > 1% over 2 minutes.
- **Rollback Command:** `docker tag searchgpt:v1.1.9 searchgpt:latest && docker compose up -d`

## 5. Handoff
- Transition to `documentation-maintainer` to update changelogs and release notes.
```

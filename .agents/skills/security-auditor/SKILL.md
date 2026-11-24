---
name: security-auditor
description: Application security reviews, secret detection, dependency vulnerability analysis, authentication/authorization checks, and secure configuration hardening.
---

# security-auditor

The `security-auditor` skill embeds continuous security throughout the Lean Software Engineering System. It identifies application security vulnerabilities, detects exposed secrets, audits dependencies, evaluates authentication and authorization controls, and hardens system configurations.

---

## When to Use This Skill

Activate this skill when:
- Conducting pre-commit, pre-merge, or pre-release security reviews.
- Auditing dependencies for known vulnerabilities (CVEs).
- Scanning code, configuration files, and git history for leaked credentials or secrets.
- Reviewing authentication, authorization, session management, or encryption logic.
- Verifying input validation and defense against OWASP Top 10 attack vectors.
- Hardening Docker containers, CI/CD pipelines, or deployment configurations.

Do not use this skill for basic functional bug fixing (use `implementation-engineer`) or general test execution (use `quality-engineer`).

---

## Core Security & Secret-Handling Rules

1. **Zero Secret Exposure**: Never output full API keys, passwords, bearer tokens, or private keys in reports, logs, commits, or chat messages. Always truncate (e.g., `sk-...3f9a`) or redact.
2. **No Unauthorized Secret Actions**: Never test, rotate, revoke, or delete credentials without explicit user confirmation.
3. **No Destructive Git Operations**: Never rewrite git history (`git filter-branch`, `git push --force`) without explicit user authorization.
4. **Distinguish Placeholders from Real Secrets**: Accurately differentiate between example configs (`YOUR_API_KEY_HERE`, `.env.example`) and actual live secrets.
5. **Immediate Flagging**: Immediately flag any newly introduced, uncommitted, or committed secret before it can be pushed.
6. **Defense in Depth**: Security must be enforced across all layers — network, transport, application, and persistence.

---

## Step-by-Step Security Audit Procedure

### 1. Secret Detection & Credential Hygiene
- Scan the working tree, staged changes, and recent git history for hardcoded secrets:
  - Tools: Gitleaks (`gitleaks detect -v`), GitGuardian (`ggshield secret scan`), Semgrep, or regex scans.
  - High-risk patterns: High-entropy strings, AWS keys (`AKIA...`), OpenAI/Gemini/Anthropic keys (`AIza...`, `sk-ant-...`, `sk-...`), private keys (`-----BEGIN PRIVATE KEY-----`), JWT tokens, database connection URLs with passwords.
- Verify that `.gitignore` correctly ignores `.env`, `*.pem`, `*.key`, `credentials.json`, and local state.

### 2. Application Vulnerability Inspection (OWASP Top 10)
- **Injection:** Check for SQL injection (raw query concatenation), command injection (`subprocess.run(..., shell=True)`), and OS command execution.
- **Cross-Site Scripting (XSS):** Ensure frontend output escaping; avoid `dangerouslySetInnerHTML` or unescaped template variables.
- **Server-Side Request Forgery (SSRF):** For applications fetching external URLs (such as RAG web fetchers), ensure:
  - URL scheme validation (allow only `http://` and `https://`).
  - Restriction of requests to internal private IP ranges (e.g., `127.0.0.1`, `169.254.169.254`, `10.0.0.0/8`, `192.168.0.0/16`).
- **Prompt Injection & AI Security:** Validate and sanitize user inputs before concatenating into LLM system prompts; enforce strict output validation schemas.
- **Path Traversal:** Validate file paths when handling user-uploaded files or downloads (`os.path.abspath`, ensuring paths stay within allowed upload root).

### 3. Dependency Vulnerability Auditing
- Audit package manifests against vulnerability databases:
  - Python: `uv run pip-audit`, `pip-audit`, `safety check`
  - JavaScript / TypeScript: `npm audit`, `pnpm audit --prod`
  - Containers: `trivy image <image-name>`
  - General: `osv-scanner --dir=.`
- Classify findings by severity (Critical, High, Medium, Low) and identify patched upgrade versions.

### 4. Authentication, Authorization & Session Hardening
- Verify token verification algorithms (enforce asymmetric algorithms like RS256; reject `none` algorithm).
- Inspect token expiration (`exp` claim) and signature verification.
- Enforce role-based access control (RBAC) on all protected routes; ensure no Insecure Direct Object References (IDOR).
- Verify CORS policies (avoid `Allow-Origin: *` in authenticated production APIs).
- Ensure secure headers (Content-Security-Policy, X-Frame-Options, Strict-Transport-Security).

### 5. Infrastructure & Container Hardening
- Dockerfile review:
  - Multi-stage build with minimal runtime base image (`alpine`, `distroless`, `slim`).
  - Container does NOT run as `root` (enforce `USER nonroot` or dedicated user).
  - Secrets are NOT baked into Docker image layers (`COPY .env ...` is prohibited).
- CI/CD workflow review:
  - Enforce branch protection and secret masking.
  - Pinned GitHub Actions versions (using full commit SHAs where possible).

---

## Deliverable Format

Output a comprehensive **Security Audit Report**:

```markdown
# Security Audit Report: [Repository / Release Candidate]

## 1. Executive Summary
- **Overall Status:** SECURE / ACTION REQUIRED / CRITICAL
- **Secrets Detected:** 0
- **High/Critical Vulnerabilities:** 0
- **Medium/Low Vulnerabilities:** 1

## 2. Findings & Risk Assessment
### Finding SEC-001: [Title, e.g. SSRF Risk in Web Scraper]
- **Severity:** Medium
- **Location:** `app/services/scraper.py#L42`
- **Description:** URL fetcher accepts arbitrary URLs without blocking internal IP addresses (RFC 1918).
- **Remediation:** Validate target IP address resolves to public range before executing HTTP request:
  ```python
  import ipaddress, socket
  def is_safe_url(url: str) -> bool: ...
  ```

## 3. Dependency Security Audit
- `pip-audit` ran against `pyproject.toml`: 0 known CVEs identified.

## 4. Secret & Credential Scan
- Verified `.gitignore`: `.env` is properly excluded.
- Zero secrets detected in git staged files.

## 5. Handoff
- Transition to `implementation-engineer` for remediation or `release-engineer` for deployment.
```

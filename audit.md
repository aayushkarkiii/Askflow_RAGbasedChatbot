# SearchGPT — Multi-Agent Engineering & Security Audit

**Audit Date:** 2026-11-24  
**Repository:** `/home/aayush/Desktop/SearchGPT`  
**Audit Scope:** Full-stack codebase review conducted across all 8 Lean Software Engineering System roles (`project-planner`, `codebase-explorer`, `architecture-designer`, `implementation-engineer`, `quality-engineer`, `security-auditor`, `release-engineer`, `documentation-maintainer`).

---

## Executive Summary & Scorecard

SearchGPT is a working single-process FastAPI + vanilla JS conversational AI & RAG prototype supporting multi-turn Gemini chat ([`/api/chat`](file:///home/aayush/Desktop/SearchGPT/app/api/routes.py#L23-L31)), multi-format document QA ([`/api/doc/ask`](file:///home/aayush/Desktop/SearchGPT/app/api/routes.py#L34-L46), [`/api/pdf/ask`](file:///home/aayush/Desktop/SearchGPT/app/api/routes.py#L49-L61)), and webpage URL QA ([`/api/url/ask`](file:///home/aayush/Desktop/SearchGPT/app/api/routes.py#L64-L76)). While local interactive chat and single-file RAG function, the project has **critical blockers** in security, error semantics, async concurrency, test coverage, and release readiness.

| Audit Discipline | Role / Skill | Status | Key Findings Summary |
|---|---|---|---|
| **1. Product & Scope** | `project-planner` | **Incomplete MVP** | `/api/url/ask` missing from frontend; allowed file extensions diverge between UI and backend; full file re-uploaded every turn. |
| **2. Codebase & Hygiene** | `codebase-explorer` | **Tech Debt** | 12+ dead functions/files (`main.py`, `debug_routes.py`, unused `pypdf`, legacy wrappers); 20 uncleaned test artifacts in `data/vectorstore/`. |
| **3. Architecture** | `architecture-designer` | **Needs Refactor** | Event-loop blocking in `async` routes; import-time ML weight loading; URL cache key stale-forever bug; HTTP `200 OK` returned for failures. |
| **4. Implementation** | `implementation-engineer` | **Bugs Present** | `chunk_text` infinite-loop edge case; unclosed `fitz` doc; `HTMLStripper` unclosed tag bug; `resp.text` crash on blocked replies; UI error history poisoning. |
| **5. Quality & Verification** | `quality-engineer` | **Critical Gap** | **0 tests** (`pytest` collects 0 items); **90 `ruff` lint errors**; `mypy` not installed; unhandled empty/corrupt/malformed-JSON edge cases. |
| **6. Security** | `security-auditor` | **Action Required** | SSRF in URL fetcher; no auth/rate-limiting + CORS `*` with `allow_credentials=True`; unpinned CDNs without SRI; `/debug/frontend` path disclosure; prompt injection risks. |
| **7. Release & Ops** | `release-engineer` | **Not Ready** | No `Dockerfile`/`.dockerignore`/CI; no `/health` probe; missing `.env.example`; unconditional no-cache middleware; runtime deps mixed with dev tools. |
| **8. Documentation** | `documentation-maintainer` | **Out of Sync** | `README.md` cites Gemini 2.5 Flash, missing `.env.example`, and deleted `requirements.txt`; missing `CHANGELOG.md` and module docstrings. |

---

## Baseline Verification & Tooling Output

Executed read-only against the current workspace:

| Check | Command | Observed Result |
|---|---|---|
| **Python Bytecode Compile** | `uv run python -m compileall -q app main.py` | **PASS** (exit code `0`) |
| **Static Linting** | `uv run ruff check app main.py --statistics` | **FAIL** — **90 errors** (`37` `UP006`, `13` `BLE001`, `10` `UP035`, `10` `RUF010`, `7` `UP045`, `4` `I001`, `3` `S110`, `2` `B008`, `2` `TRY201`, `1` `PLR1730`, `1` `RUF059`) |
| **Test Suite** | `uv run pytest` | **EMPTY** — `collected 0 items` (exit code `5` under `-v`; no `tests/` directory) |
| **Frontend JS Syntax** | `node -c frontend/script.js` | **PASS** (exit code `0`) |
| **Lockfile Sync** | `uv lock --check` | **PASS** (`Resolved 100 packages in 1ms`) |
| **Type Checker** | `uv run mypy app` | **Not Installed** (`mypy` missing from `.venv`) |
| **CVE Audit** | `uv run pip-audit` | **Not Installed** (`pip-audit` missing from `.venv`) |
| **Installed Web/LLM Versions** | `importlib.metadata` | `fastapi==0.115.0`, `starlette==0.38.6`, `google-generativeai==0.7.2` |
| **Secret & Ignore Scan** | `.gitignore` + `git log --all` + `.env` keys check | `.env` properly gitignored (`GEMINI_API_KEY=<REDACTED>`); 0 secrets committed in git history |
| **Vectorstore Disk Usage** | `du -sh data/vectorstore` | `116K` across 20 files (10 `.index` + `.meta.json` pairs) |

---

## 1. Product & Scope Audit (`project-planner`)

### Backend vs. Frontend Feature Parity

| Capability | Backend | Frontend | Gap |
|---|---|---|---|
| **Direct Multi-Turn Chat** | `POST /api/chat` ([`routes.py`](file:///home/aayush/Desktop/SearchGPT/app/api/routes.py#L23-L31)) | `callChat()` ([`script.js`](file:///home/aayush/Desktop/SearchGPT/frontend/script.js#L35-L53)) | Client memory only; lost on refresh |
| **Document RAG** | `POST /api/doc/ask` & `/api/pdf/ask` ([`routes.py`](file:///home/aayush/Desktop/SearchGPT/app/api/routes.py#L34-L61)) | `callDocAsk()` ([`script.js`](file:///home/aayush/Desktop/SearchGPT/frontend/script.js#L55-L72)) | Re-uploads full binary file every follow-up turn |
| **Extended Formats** (`.rst`, `.log`, `.json`, `.csv`) | `SUPPORTED_EXTENSIONS` ([`file_service.py`](file:///home/aayush/Desktop/SearchGPT/app/services/file_service.py#L7-L17)) | Blocked by UI whitelist ([`index.html`](file:///home/aayush/Desktop/SearchGPT/frontend/index.html#L78), [`script.js`](file:///home/aayush/Desktop/SearchGPT/frontend/script.js#L328)) | Backend supports more formats than UI allows |
| **Webpage URL RAG** | `POST /api/url/ask` ([`routes.py`](file:///home/aayush/Desktop/SearchGPT/app/api/routes.py#L64-L76)) | **Missing** | Major MVP gap: no URL input or caller in `frontend/` |
| **Source Citations** | Top-5 300-char snippets ([`rag_service.py`](file:///home/aayush/Desktop/SearchGPT/app/services/rag_service.py#L60)) | `.sources-drawer` ([`script.js`](file:///home/aayush/Desktop/SearchGPT/frontend/script.js#L148-L166)) | No chunk scores, page numbers, or URL metadata |
| **Diagnostics / Health** | `GET /debug/frontend` ([`routes.py`](file:///home/aayush/Desktop/SearchGPT/app/api/routes.py#L79-L109)) | N/A | Exposes filesystem info; lacks `/health` probe |

### Operational & UX Constraints
- **Client-only session state**: Refreshing the browser clears `conversationHistory` and `attachedFile` ([`script.js`](file:///home/aayush/Desktop/SearchGPT/frontend/script.js#L3-L4)).
- **Single-attachment limit**: Only one `attachedFile` can be active per thread; multi-document or document+URL queries are unsupported.
- **No Markdown rendering or streaming**: `appendAssistantMessage()` ([`script.js`](file:///home/aayush/Desktop/SearchGPT/frontend/script.js#L113-L203)) escapes HTML with `whitespace-pre-wrap`, causing Markdown from Gemini (e.g. `**bold**`, code fences, and quota warnings) to display raw syntax.

---

## 2. Codebase Reconnaissance & Dead Code (`codebase-explorer`)

### Core Stack & Runtime Entry Points
- **App Entry**: [`app/main.py`](file:///home/aayush/Desktop/SearchGPT/app/main.py#L8-L41) (`create_app()` -> `app`) registers CORS, `add_no_cache_headers`, [`router`](file:///home/aayush/Desktop/SearchGPT/app/api/routes.py#L8), and mounts `StaticFiles(directory="frontend", html=True)` at `/`.
- **LLM & Embeddings**: `google-generativeai==0.7.2` defaulting to `gemini-3.5-flash-lite` with fallback to `gemini-2.5-flash` ([`config.py`](file:///home/aayush/Desktop/SearchGPT/app/core/config.py#L19), [`llm.py`](file:///home/aayush/Desktop/SearchGPT/app/core/llm.py#L5)); `sentence-transformers/all-MiniLM-L6-v2` with automatic CPU fallback for GPUs below CUDA compute capability `7.5` ([`embedding_service.py`](file:///home/aayush/Desktop/SearchGPT/app/services/embedding_service.py#L9-L25)); `faiss.IndexFlatIP` persisted to `data/vectorstore/` ([`vector_service.py`](file:///home/aayush/Desktop/SearchGPT/app/services/vector_service.py#L49-L96)).

### Dead / Unused Code & Dependencies
| Item | Location | Observation |
|---|---|---|
| Root `main.py` | [`main.py`](file:///home/aayush/Desktop/SearchGPT/main.py#L1-L6) | Untouched `uv init` stub printing `"Hello from project!"` |
| `debug_routes.py` | [`app/api/debug_routes.py`](file:///home/aayush/Desktop/SearchGPT/app/api/debug_routes.py#L1-L14) | Defines `/debug/methods` (`methods=["*"]`); never imported or mounted |
| `pypdf==5.1.0` | [`pyproject.toml`](file:///home/aayush/Desktop/SearchGPT/pyproject.toml#L15) | Declared dependency; never imported (`pymupdf` is used instead) |
| `Settings.uploads_dir` | [`app/core/config.py`](file:///home/aayush/Desktop/SearchGPT/app/core/config.py#L13,L24) | Points to `data/uploads`; unused |
| `generate_answer()` | [`app/core/llm.py`](file:///home/aayush/Desktop/SearchGPT/app/core/llm.py#L37-L63) | Single-turn LLM helper; never called |
| `answer_with_rag()` | [`app/services/rag_service.py`](file:///home/aayush/Desktop/SearchGPT/app/services/rag_service.py#L66-L72) | Unused wrapper (`pdf_ask_endpoint` calls `answer_with_rag_doc`) |
| `is_supported_document()` & `save_upload_to_disk()` | [`app/services/file_service.py`](file:///home/aayush/Desktop/SearchGPT/app/services/file_service.py#L20-L23,L53-L60) | Never called by routes or RAG service |
| Legacy PDF `VectorService` methods | [`app/services/vector_service.py`](file:///home/aayush/Desktop/SearchGPT/app/services/vector_service.py#L27-L47,L63-L73,L116-L117) | `build_index`, `_load_and_chunk`, `build_or_load`, and `build_or_load_index_for_upload` are never called |
| `torch` import | [`app/services/embedding_service.py`](file:///home/aayush/Desktop/SearchGPT/app/services/embedding_service.py#L3) | Imported directly despite being only a transitive dependency in `pyproject.toml` |

---

## 3. System Architecture Audit (`architecture-designer`)

### Current Request & Blocking Topology

```mermaid
flowchart LR
    UI["frontend/script.js"] -->|POST /api/chat| ChatRoute["def chat_endpoint"]
    UI -->|POST /api/doc/ask| DocRoute["async def doc_ask_endpoint"]
    Unused["No UI Caller"] -.->|POST /api/url/ask| UrlRoute["async def url_ask_endpoint"]

    DocRoute -->|sync blocking on event loop| RagDoc["answer_with_rag_doc"]
    UrlRoute -->|async httpx then sync blocking| RagUrl["answer_with_rag_url"]

    RagDoc --> FileSvc["file_service + pdf_service"]
    RagDoc --> VecSvc["VectorService (import-time singleton)"]
    RagUrl --> UrlSvc["url_service (no SSRF guard)"]
    RagUrl --> VecSvc

    VecSvc --> Embed["SentenceTransformer + PyTorch"]
    VecSvc --> Disk[("data/vectorstore/*.index + .meta.json")]
    ChatRoute --> LLM["core/llm.py (sync genai.configure per call)"]
    RagDoc --> LLM
    RagUrl --> LLM
```

### Architectural Weaknesses
1. **Severe Event-Loop Blocking in `async def` Routes**:
   - [`doc_ask_endpoint`](file:///home/aayush/Desktop/SearchGPT/app/api/routes.py#L34-L46), [`pdf_ask_endpoint`](file:///home/aayush/Desktop/SearchGPT/app/api/routes.py#L49-L61), and [`url_ask_endpoint`](file:///home/aayush/Desktop/SearchGPT/app/api/routes.py#L64-L76) are `async def`, yet run synchronous PyMuPDF parsing, `SentenceTransformer.encode()`, `faiss` disk/index ops, and blocking `google.generativeai` network calls directly on the asyncio event loop. Under load, one RAG request stalls the entire worker.
2. **Broken HTTP Error Contract (`200 OK` on Errors)**:
   - [`app/api/routes.py`](file:///home/aayush/Desktop/SearchGPT/app/api/routes.py#L30-L31,L45-L46,L60-L61,L75-L76), [`app/services/rag_service.py`](file:///home/aayush/Desktop/SearchGPT/app/services/rag_service.py#L62-L63,L85-L94,L124-L125), and [`app/core/llm.py`](file:///home/aayush/Desktop/SearchGPT/app/core/llm.py#L57-L61,L95-L99) catch failures and return **HTTP 200** with UI strings (`"⚠️ ..."`). The frontend [`callChat`](file:///home/aayush/Desktop/SearchGPT/frontend/script.js#L48-L51) / [`callDocAsk`](file:///home/aayush/Desktop/SearchGPT/frontend/script.js#L67-L70) checks `if (!res.ok)`, so backend errors bypass `#errorBanner` and get saved into `conversationHistory`.
3. **Import-Time Heavyweight Side Effects & Uncached Config**:
   - [`vector_service_singleton = VectorService()`](file:///home/aayush/Desktop/SearchGPT/app/services/vector_service.py#L113) loads PyTorch and `all-MiniLM-L6-v2` at import time instead of FastAPI `lifespan`, slowing tests and imports.
   - [`_get_genai_model()`](file:///home/aayush/Desktop/SearchGPT/app/core/llm.py#L20) calls global `genai.configure(api_key=...)` on every request; [`get_settings()`](file:///home/aayush/Desktop/SearchGPT/app/core/config.py#L16) is uncached (`@lru_cache` missing) and relies on `os.getcwd()`.
4. **Transport & Presentation Coupling**:
   - [`rag_service.py`](file:///home/aayush/Desktop/SearchGPT/app/services/rag_service.py#L5) and [`file_service.py`](file:///home/aayush/Desktop/SearchGPT/app/services/file_service.py#L5) depend on `fastapi.UploadFile`.
   - `chunk_text` ([`pdf_service.py`](file:///home/aayush/Desktop/SearchGPT/app/services/pdf_service.py#L17-L34)) is generic text chunking placed inside the PDF parser module.
5. **Vector Cache Design Flaws**:
   - **Double-hashing**: [`rag_service.py`](file:///home/aayush/Desktop/SearchGPT/app/services/rag_service.py#L32-L35) computes `SHA256(file_bytes)` and passes it to [`build_or_load_text`](file:///home/aayush/Desktop/SearchGPT/app/services/vector_service.py#L76), which hashes that hex digest a second time.
   - **Unversioned keys & non-atomic writes**: Cache keys omit embedding model and chunk size; [`save_index`](file:///home/aayush/Desktop/SearchGPT/app/services/vector_service.py#L49-L54) writes `.index` and `.meta.json` sequentially without temp files + `os.replace` or locking; `data/vectorstore/` has no LRU eviction or disk cap.
   - **Per-turn re-upload**: `callDocAsk()` resends the entire document every turn instead of returning/referencing a `doc_id`.

### Recommended ADRs
- **ADR-001**: Reference-based document indexing (`POST /api/docs` -> `doc_id`) with versioned cache keys (`sha256(bytes + model + chunk_params)`), atomic writes, and bounded eviction.
- **ADR-002**: Threadpool offloading (`anyio.to_thread.run_sync`) for CPU/ML/FAISS work and async LLM client with explicit timeouts.
- **ADR-003**: Typed Pydantic request/response schemas and domain exception handlers returning standard `4xx`/`5xx` JSON error payloads.
- **ADR-004**: SSRF-safe URL validation + content-hash/TTL vector keying for `/api/url/ask`.
- **ADR-005**: FastAPI `lifespan`-managed `EmbeddingService`, `httpx.AsyncClient`, and `@lru_cache` `Settings`.

---

## 4. Code Implementation Review (`implementation-engineer`)

### Verified Bugs & Logic Defects

1. **URL Cache Stale-Forever Bug & Wasted Fetch** ([`rag_service.py`](file:///home/aayush/Desktop/SearchGPT/app/services/rag_service.py#L84-L98), [`vector_service.py`](file:///home/aayush/Desktop/SearchGPT/app/services/vector_service.py#L75-L81)):
   - `answer_with_rag_url` fetches live HTML on every call, then passes `doc_id_seed=url`. `build_or_load_text` hashes only `url` and ignores `url_text`. On cache hit, it discards the freshly downloaded webpage text and queries the stale index from the first fetch.
2. **Infinite Loop & Handle Leak in `pdf_service.py`** ([`pdf_service.py`](file:///home/aayush/Desktop/SearchGPT/app/services/pdf_service.py#L6-L34)):
   - `chunk_text` does not validate `chunk_size > 0` or `chunk_overlap < chunk_size`; `chunk_overlap >= chunk_size` causes an infinite `while` loop (`start = max(end - chunk_overlap, 0)`).
   - `fitz.open(stream=pdf_bytes, filetype="pdf")` is never closed (`with fitz.open(...) as doc:` missing).
3. **LLM History & Safety-Block Crashes** ([`llm.py`](file:///home/aayush/Desktop/SearchGPT/app/core/llm.py#L27-L34,L47,L76-L85)):
   - `_format_history` calls `msg.get(...)` and `.strip()` without verifying items are `dict`s with `str` values — e.g. `history='["hi"]'` or `content: null` raises `AttributeError`.
   - `history[-max_history_turns:]` counts messages (`10` = 5 turn pairs), not turns, and does not enforce alternating `user`/`model` roles.
   - `getattr(resp, "text", "").strip()` fails when Google SDK's `resp.text` `@property` raises `ValueError` on safety-blocked/empty candidate responses.
4. **`HTMLStripper` Text-Drop Bug & URL Validation Gaps** ([`url_service.py`](file:///home/aayush/Desktop/SearchGPT/app/services/url_service.py#L21-L46)):
   - In `HTMLStripper`, any unclosed tag in `IGNORE_TAGS` (`script`, `style`, `head`, `title`, `noscript`, `svg`, `iframe`) leaves `self.ignore_depth > 0`, dropping all subsequent webpage text.
   - `normalize_url("ftp://example.com")` produces `"https://ftp://example.com"`, and `normalize_url("")` produces `"https://"`.
5. **Silent Extension Bypass in `file_service.py`** ([`file_service.py`](file:///home/aayush/Desktop/SearchGPT/app/services/file_service.py#L40-L49)):
   - Unrecognized file extensions fall through to UTF-8 decoding instead of being rejected, and the error message (`"Supported formats: PDF, TXT, Markdown (.md)."`) contradicts `SUPPORTED_EXTENSIONS` (9 formats). `save_upload_to_disk` crashes if `upload.filename` is `None`.
6. **Vector Index Inconsistencies** ([`vector_service.py`](file:///home/aayush/Desktop/SearchGPT/app/services/vector_service.py#L38,L56-L73,L92)):
   - `build_or_load` saves empty indexes to disk whereas `build_or_load_text` skips saving when empty; `load_index` does not catch corrupt `.index`/`.meta.json` or verify `len(chunks) == index.ntotal`.
7. **Multi-Turn RAG Retrieval Blindness** ([`rag_service.py`](file:///home/aayush/Desktop/SearchGPT/app/services/rag_service.py#L40,L106)):
   - Follow-up queries (e.g. `"explain point 2"`) are embedded verbatim without conversational query rewriting, often retrieving unrelated chunks.

### Silent Exception Swallowing & Missing Logging
- No module uses Python's `logging` module.
- Silent `except Exception: pass` occurs in [`_parse_history`](file:///home/aayush/Desktop/SearchGPT/app/api/routes.py#L18-L19), [`_get_optimal_device`](file:///home/aayush/Desktop/SearchGPT/app/services/embedding_service.py#L16-L17), and [`extract_document_text`](file:///home/aayush/Desktop/SearchGPT/app/services/file_service.py#L45-L46).
- `try/except` blocks in [`routes.py`](file:///home/aayush/Desktop/SearchGPT/app/api/routes.py#L41-L46,L56-L61,L71-L76) wrap functions in `rag_service.py` that already catch all `Exception`s, making the route-level catches largely dead code.

### Frontend DOM / JS Edge Cases ([`index.html`](file:///home/aayush/Desktop/SearchGPT/frontend/index.html), [`script.js`](file:///home/aayush/Desktop/SearchGPT/frontend/script.js))
- **`New Topic` race condition**: [`resetConversation()`](file:///home/aayush/Desktop/SearchGPT/frontend/script.js#L274-L297) does not abort an in-flight `fetch` (`AbortController` absent), keeps `attachedFile`, and forgets to hide `#clearBtn`.
- **`msgId` collision**: `'msg-' + Date.now()` ([`script.js`](file:///home/aayush/Desktop/SearchGPT/frontend/script.js#L118)) collides if two messages render within the same millisecond.
- **File selection bugs**: `file.name.split('.').pop()` treats extensionless `"README"` as `".readme"`; invalid file selection leaves `fileInput.value` set so re-picking the same file fails to fire `change`.
- **Non-HTTPS clipboard failure**: `navigator.clipboard` is undefined on non-secure origins (`http://0.0.0.0:8000` / LAN IPs), silently failing in `.catch(() => {})`.
- **`formatBytes` overflow**: `sizes` ends at `'GB'` (`>= 1 TB` yields `undefined`).
- **Styling & Accessibility**: Uses Tailwind v4 utility names (`shadow-xs`, `shadow-2xs`, `rounded-tr-xs`) against Tailwind v3 Play CDN; lacks `aria-label` on icon buttons, `role="alert"` on `#errorBanner`, `aria-live="polite"` on `#typingIndicator`, and `type="button"` on dynamically created `.copy-btn` / `.toggle-sources-btn`.

---

## 5. Quality & Verification Audit (`quality-engineer`)

- **Test Suite Status**: `uv run pytest` collects **0 tests** (`tests/` directory absent; `pytest-asyncio` and `pytest-cov` absent).
- **Linting Status**: `uv run ruff check app main.py` fails with **90 errors**, including:
  - `13` blind `except Exception` (`BLE001`)
  - `3` silent `try/except/pass` (`S110`)
  - `2` FastAPI `B008` (`File(...)` in argument defaults)
  - `1` unused unpacked variable `scores` in [`vector_service.py`](file:///home/aayush/Desktop/SearchGPT/app/services/vector_service.py#L104) (`RUF059`)
  - `54` legacy typing / import / formatting issues (`UP006`, `UP035`, `UP045`, `I001`, `RUF010`)
- **Missing Tooling Configs**: [`pyproject.toml`](file:///home/aayush/Desktop/SearchGPT/pyproject.toml) has no `[tool.pytest.ini_options]`, `[tool.ruff]`, or `[tool.mypy]` sections.

### Unhandled Boundary & Edge Case Matrix
| Scenario | Current Behavior | Expected Behavior |
|---|---|---|
| Empty `question` (`"   "`) via API | Embedded & sent to Gemini | Reject with `422 Unprocessable Entity` |
| Empty `.txt`/`.md` or `0`-byte PDF | Returns HTTP `200` with `"no extractable text"` or `"⚠️ ..."` | Reject with `400`/`422` JSON error |
| Encrypted / corrupt PDF | Unhandled `fitz` exception -> HTTP `200` warning string | Explicit `422` error distinguishing encrypted vs corrupt PDF |
| Oversized upload / huge webpage | Full body buffered into RAM (`file.read()` / `resp.text`) | Streaming cap returning `413 Payload Too Large` |
| Malformed `history` JSON (`"{bad"`) | Silently treated as `[]` | Return `400`/`422` validation error |
| Malformed `history` items (`["bad"]`) | `AttributeError` in `_format_history` -> HTTP `200` error string | Pydantic schema validation -> `422` |
| Missing/invalid `GEMINI_API_KEY` | Parses file/URL & computes embeddings *before* failing with HTTP `200` | Fail fast at startup/boundary with `503`/`500` |
| Gemini `429` Quota Exhaustion | Returns HTTP `200` Markdown string + `sources`; saved in chat history | Return `429` JSON error; keep history clean |
| Non-HTML URL (`application/pdf`, image) | Passed to `HTMLStripper` -> `"no readable text"` or garbage | Check `Content-Type` header before parsing |

---

## 6. Security Audit (`security-auditor`)

### Secret & Credential Scan
- **Status:** **CLEAN** — `.gitignore` excludes `.env`, `data/vectorstore/`, and `data/uploads/`. `git log --all` confirms `.env` has never been committed and 0 secret patterns appear in tracked source files.

### Security Findings

#### SEC-001 (High): Server-Side Request Forgery (SSRF) & Unbounded Fetch
- **Locations**: [`app/services/url_service.py`](file:///home/aayush/Desktop/SearchGPT/app/services/url_service.py#L41-L80), [`app/api/routes.py`](file:///home/aayush/Desktop/SearchGPT/app/api/routes.py#L64-L76)
- **Risk**: `extract_url_text()` accepts arbitrary URLs, follows redirects (`follow_redirects=True`), and buffers full responses (`resp.text`) without validating resolved IPs against loopback (`127.0.0.1`, `::1`), RFC 1918 (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`), or cloud metadata (`169.254.169.254`). Error messages expose HTTP status/connection details, enabling internal port probing.
- **Fix**: Validate scheme (`http`/`https`), resolve DNS and block non-global IPs on every redirect hop (`follow_redirects=False` or custom hook), verify `Content-Type`, and stream-cap response bytes.

#### SEC-002 (High): Unauthenticated Endpoints + Permissive CORS (`*` with `allow_credentials=True`)
- **Locations**: [`app/main.py`](file:///home/aayush/Desktop/SearchGPT/app/main.py#L12-L18), [`app/api/routes.py`](file:///home/aayush/Desktop/SearchGPT/app/api/routes.py#L23-L109)
- **Risk**: `CORSMiddleware` combines `allow_origins=["*"]` with `allow_credentials=True` while all endpoints lack authentication and rate limiting, exposing the `GEMINI_API_KEY` quota, CPU/disk resources, and SSRF surface to any caller or cross-origin site.
- **Fix**: Configure explicit allowed origins via env settings, set `allow_credentials=False` if cookies aren't used, and add auth + rate limiting for non-local deployments.

#### SEC-003 (High): Unpinned CDN Scripts Without SRI & Missing Security Headers / CSP
- **Locations**: [`frontend/index.html`](file:///home/aayush/Desktop/SearchGPT/frontend/index.html#L7,L151,L189-L196), [`app/main.py`](file:///home/aayush/Desktop/SearchGPT/app/main.py#L20-L28)
- **Risk**: Tailwind (`cdn.tailwindcss.com`) and `lucide@latest` (`unpkg.com`) load without pinned versions or `integrity` (SRI) hashes, creating third-party supply-chain XSS exposure. No `Content-Security-Policy`, `X-Content-Type-Options: nosniff`, or `X-Frame-Options` headers are sent, and inline `onsubmit`/`<script>` blocks prevent strict CSP. (Dynamic strings in `script.js` currently pass through `escapeHtml`, though refactoring to `textContent`/DOM nodes is safer.)
- **Fix**: Bundle/self-host CSS and icons (or pin versions with SRI), move inline handlers into `script.js`, and add security headers middleware.

#### SEC-004 (High): Upload Memory/CPU/Disk DoS & Unenforced File Validation
- **Locations**: [`app/services/rag_service.py`](file:///home/aayush/Desktop/SearchGPT/app/services/rag_service.py#L24-L40), [`app/services/file_service.py`](file:///home/aayush/Desktop/SearchGPT/app/services/file_service.py#L20-L60), [`app/services/vector_service.py`](file:///home/aayush/Desktop/SearchGPT/app/services/vector_service.py#L23-L25)
- **Risk**: `await file.read()` buffers unbounded uploads in RAM; PyMuPDF has no page/character cap; `is_supported_document()` is unused; `/api/pdf/ask` does not verify `%PDF-` magic bytes; `VectorService._index_paths` does not validate `doc_id` hex format; unused `save_upload_to_disk` lacks path-containment (`is_relative_to`) and safe filename generation.
- **Fix**: Enforce chunked max upload size (`413`), validate extensions/magic bytes (`415`), bound page/text counts, validate `doc_id` (`^[0-9a-f]{64}$`), and harden or remove `save_upload_to_disk`.

#### SEC-005 (Medium): Prompt Injection & Client-Forged History
- **Locations**: [`app/core/llm.py`](file:///home/aayush/Desktop/SearchGPT/app/core/llm.py#L27-L34,L66-L86), [`app/services/rag_service.py`](file:///home/aayush/Desktop/SearchGPT/app/services/rag_service.py#L46-L51,L109-L114)
- **Risk**: Clients control `history` roles (`"user"` vs `"model"`) and can inject forged assistant turns; retrieved document/URL text and filenames are interpolated into prompts without explicit untrusted-data delimiters.
- **Fix**: Validate `history` with strict Pydantic models/bounds, isolate context inside explicit XML/markdown delimiters, and instruct the model to ignore instructions inside retrieved context.

#### SEC-006 (Medium): Active Debug Information Disclosure (`/debug/frontend`)
- **Locations**: [`app/api/routes.py`](file:///home/aayush/Desktop/SearchGPT/app/api/routes.py#L79-L109), [`app/api/debug_routes.py`](file:///home/aayush/Desktop/SearchGPT/app/api/debug_routes.py#L6-L13)
- **Risk**: `GET /debug/frontend` is mounted on the main router and returns absolute server working directory paths (`os.getcwd()`) and file previews; `debug_routes.py` sits dormant with `methods=["*"]`.
- **Fix**: Remove `/debug/frontend` (or gate behind `DEBUG=true`) and delete `app/api/debug_routes.py`.

#### SEC-007 (Medium): Exception Leakage & Dependency Hygiene
- **Locations**: [`app/api/routes.py`](file:///home/aayush/Desktop/SearchGPT/app/api/routes.py#L31,L46,L61,L76), [`pyproject.toml`](file:///home/aayush/Desktop/SearchGPT/pyproject.toml#L9-L15)
- **Risk**: Raw `str(exc)` strings are sent to clients; `starlette==0.38.6` (pulled by `fastapi==0.115.0`), `google-generativeai==0.7.2`, and unused `pypdf==5.1.0` are older/deprecated packages, while `pip-audit` is not installed to verify CVEs.
- **Fix**: Sanitize client error responses, remove unused `pypdf`, upgrade `fastapi`/`starlette`, migrate to `google-genai`, and run `pip-audit` in CI.

---

## 7. Release & Deployment Readiness Audit (`release-engineer`)

**Verdict: NOT READY FOR PRODUCTION**

1. **Missing Containerization**: No `Dockerfile`, `.dockerignore`, or `docker-compose.yml` exists. Without `.dockerignore`, a container build context risks copying `.env`, `.venv/`, `.git/`, and local `data/vectorstore/` artifacts.
2. **Missing CI/CD**: No `.github/workflows/` or pipeline definitions exist for linting, `pytest`, `pip-audit`, secret scanning, or image builds.
3. **Missing `/health` Probe & CWD Fragility**: No `/health` or `/ready` endpoint exists for liveness/readiness probes. [`app/main.py`](file:///home/aayush/Desktop/SearchGPT/app/main.py#L33) uses relative `StaticFiles(directory="frontend", html=True)`, failing if started outside repo root.
4. **Missing `.env.example`**: Referenced in `README.md`, absent from repo root.
5. **Dev Middleware Always Active**: [`add_no_cache_headers`](file:///home/aayush/Desktop/SearchGPT/app/main.py#L20-L28) disables static caching unconditionally instead of gating on `ENV=development`.
6. **Packaging (`pyproject.toml`) Issues**:
   - Placeholder metadata: `name = "project"`, `description = "Add your description here"`.
   - Loose `>=` lower bounds on `pymupdf>=2.1`, `python-multipart>=0.0.34`, `ruff>=0.17.6`.
   - `pytest==8.2.2` and `ruff>=0.17.6` sit in runtime `[project].dependencies` instead of `[dependency-groups]`.
7. **Runtime Artifact & Repo Hygiene**:
   - `data/vectorstore/` contains 20 local test/runtime files without eviction or volume mount docs.
   - Working tree currently holds 15 modified tracked files and 4 untracked agent config files/dirs (`AGENTS.md`, `GEMINI.md`, `.agents/`, `skills-lock.json`) needing clean commit boundaries before any release.

---

## 8. Documentation Audit (`documentation-maintainer`)

1. **Broken Quickstart References in `README.md`**:
   - References non-existent `.env.example` ([`README.md`](file:///home/aayush/Desktop/SearchGPT/README.md#L197,L224)) and deleted `requirements.txt` ([`README.md`](file:///home/aayush/Desktop/SearchGPT/README.md#L199,L219), removed in commit `12f3659`).
   - Missing `CHANGELOG.md`.
2. **Model, Env & Pipeline Drift in `README.md`**:
   - Cites `Google Gemini 2.5 Flash` across docs, whereas code defaults to `gemini-3.5-flash-lite` ([`config.py`](file:///home/aayush/Desktop/SearchGPT/app/core/config.py#L19)) with fallback to `gemini-2.5-flash` ([`llm.py`](file:///home/aayush/Desktop/SearchGPT/app/core/llm.py#L5)).
   - Documents only `GEMINI_API_KEY`, omitting optional `GEMINI_MODEL` and `PROJECT_ROOT`.
   - Architecture/sequence diagrams omit [`app/services/file_service.py`](file:///home/aayush/Desktop/SearchGPT/app/services/file_service.py), `/api/doc/ask`, `history` fields, and double-hashing behavior.
   - API docs claim all endpoints accept `application/x-www-form-urlencoded` or `multipart/form-data`, overlooking that `/api/doc/ask` and `/api/pdf/ask` require `multipart/form-data` and `/debug/frontend` is `GET`.
   - Lists Webpage URL RAG as a primary user flow even though it is currently unreachable from the UI.
3. **Docstring Coverage Gaps**:
   - All 13 Python files lack module-level docstrings.
   - Missing docstrings on [`create_app`](file:///home/aayush/Desktop/SearchGPT/app/main.py#L8), [`_parse_history`](file:///home/aayush/Desktop/SearchGPT/app/api/routes.py#L11), [`Settings`](file:///home/aayush/Desktop/SearchGPT/app/core/config.py#L9), [`EmbeddingService`](file:///home/aayush/Desktop/SearchGPT/app/services/embedding_service.py#L21), [`extract_pdf_text`](file:///home/aayush/Desktop/SearchGPT/app/services/pdf_service.py#L6), [`chunk_text`](file:///home/aayush/Desktop/SearchGPT/app/services/pdf_service.py#L17), [`HTMLStripper`](file:///home/aayush/Desktop/SearchGPT/app/services/url_service.py#L17), [`VectorService`](file:///home/aayush/Desktop/SearchGPT/app/services/vector_service.py#L18), and others.
   - Outdated docstrings on [`doc_ask_endpoint`](file:///home/aayush/Desktop/SearchGPT/app/api/routes.py#L40) and [`answer_with_rag_doc`](file:///home/aayush/Desktop/SearchGPT/app/services/rag_service.py#L22) list only PDF/TXT/MD, omitting `.rst`/`.log`/`.json`/`.csv`.

---

## 9. Prioritized Remediation Roadmap

### P0 — Immediate (Security, Correctness & MVP Parity)
1. **Harden URL Fetcher against SSRF & DoS** ([`app/services/url_service.py`](file:///home/aayush/Desktop/SearchGPT/app/services/url_service.py)): Block private/loopback/metadata IPs on initial DNS lookup and all redirects; enforce `Content-Type` and streaming byte limits; fix `HTMLStripper` unclosed-tag depth and URL validation.
2. **Fix URL Cache Staleness** ([`app/services/rag_service.py`](file:///home/aayush/Desktop/SearchGPT/app/services/rag_service.py#L98)): Key URL indexes by `sha256(normalized_url + content_hash)` (or TTL) instead of static `url`.
3. **Fix Error Contract & History Poisoning** ([`app/api/routes.py`](file:///home/aayush/Desktop/SearchGPT/app/api/routes.py), [`app/core/llm.py`](file:///home/aayush/Desktop/SearchGPT/app/core/llm.py), [`frontend/script.js`](file:///home/aayush/Desktop/SearchGPT/frontend/script.js)): Return proper `4xx`/`5xx` JSON errors (using Pydantic schemas and domain exceptions); prevent failed/quota answers from entering `conversationHistory`.
4. **Restore URL RAG in UI & Align Extensions** ([`frontend/index.html`](file:///home/aayush/Desktop/SearchGPT/frontend/index.html), [`frontend/script.js`](file:///home/aayush/Desktop/SearchGPT/frontend/script.js)): Expose URL attachment/query flow (`/api/url/ask`) or explicitly deprecate it; align accepted file extensions and enforce upload size/magic-byte validation (`413`/`415`).
5. **Lock Down CORS, Debug Routes & Dependencies** ([`app/main.py`](file:///home/aayush/Desktop/SearchGPT/app/main.py), [`app/api/routes.py`](file:///home/aayush/Desktop/SearchGPT/app/api/routes.py), [`pyproject.toml`](file:///home/aayush/Desktop/SearchGPT/pyproject.toml)): Replace wildcard CORS + credentials; remove `/debug/frontend` and [`debug_routes.py`](file:///home/aayush/Desktop/SearchGPT/app/api/debug_routes.py); remove unused `pypdf` and `main.py`; upgrade `fastapi`/`starlette` and migrate to `google-genai`; run `pip-audit`.

### P1 — High Priority (Architecture, Performance & Testing)
1. **Unblock Async Event Loop & Lifespan Management**: Move `EmbeddingService` and `httpx.AsyncClient` to FastAPI `lifespan`; offload PDF parsing, embedding inference, FAISS I/O, and sync SDK calls off the event loop (`anyio.to_thread.run_sync`).
2. **Fix Core Bugs**: Validate `chunk_overlap < chunk_size` and close `fitz.open` with `with` in [`pdf_service.py`](file:///home/aayush/Desktop/SearchGPT/app/services/pdf_service.py); safely parse `resp.text` and validate `history` item types in [`llm.py`](file:///home/aayush/Desktop/SearchGPT/app/core/llm.py); make [`save_index`](file:///home/aayush/Desktop/SearchGPT/app/services/vector_service.py#L49) atomic and validate `doc_id` hex format.
3. **Eliminate Per-Turn Re-Uploads & Frontend Races**: Add `doc_id` reference session flow (`POST /api/docs`); add `AbortController` on `New Topic` in [`script.js`](file:///home/aayush/Desktop/SearchGPT/frontend/script.js); self-host/pin Tailwind & Lucide with SRI and add CSP headers.
4. **Create Automated Test Suite (`tests/`) & Fix `ruff` Violations**: Add `pytest` unit and `TestClient` API tests covering chat, doc/URL RAG, SSRF, boundary cases, and error status codes; resolve all 90 `ruff` warnings.

### P2 — Release & Documentation Hardening
1. **Add Production & CI Assets**: Create `.env.example`, `GET /health`, `Dockerfile` (multi-stage, non-root `app`, `HEALTHCHECK`), `.dockerignore`, `.github/workflows/ci.yml`, and gate no-cache middleware behind `ENV=development`.
2. **Clean Repo & Update Docs**: Update [`pyproject.toml`](file:///home/aayush/Desktop/SearchGPT/pyproject.toml) metadata & dependency groups; sync [`README.md`](file:///home/aayush/Desktop/SearchGPT/README.md) with actual endpoints/models; add `CHANGELOG.md` and module docstrings; clean test artifacts from `data/vectorstore/`.

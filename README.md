# AskFlow

AskFlow is a single-process conversational AI and Retrieval-Augmented Generation (RAG) web application built with **FastAPI**, **FAISS**, **SentenceTransformers**, **PyMuPDF**, and **Google Gemini**. It provides multi-turn conversational topic memory alongside grounded document question answering and a webpage URL RAG API.

---

## 1. System Architecture

AskFlow follows a layered monolith architecture inside a single ASGI process (`app/main.py`). The browser client manages active conversation turns and file attachments in memory, while FastAPI routes orchestrate text extraction, vector indexing, similarity retrieval, and multi-turn LLM synthesis.

```mermaid
flowchart TD
    User["Browser Client (frontend/index.html + script.js)"] -->|"Static Assets (GET /)"| Static["FastAPI StaticFiles Mount"]
    User -->|"POST /api/chat (Form + History)"| Gateway["FastAPI App (app/main.py)"]
    User -->|"POST /api/doc/ask (Multipart File + History)"| Gateway
    APIClient["External API Caller"] -->|"POST /api/url/ask or /api/pdf/ask"| Gateway

    subgraph Middleware ["HTTP Middleware (app/main.py)"]
        Gateway --> CORS["CORSMiddleware + No-Cache Headers"]
    end

    subgraph Routing ["API Layer (app/api/routes.py)"]
        CORS --> ChatRoute["/api/chat"]
        CORS --> DocRoute["/api/doc/ask and /api/pdf/ask"]
        CORS --> UrlRoute["/api/url/ask"]
        CORS --> DebugRoute["/debug/frontend"]
    end

    subgraph Services ["Service Layer (app/services)"]
        ChatRoute --> ChatSvc["chat_service.py (answer_chat)"]
        DocRoute --> RagSvc["rag_service.py (answer_with_rag_doc)"]
        UrlRoute --> RagUrlSvc["rag_service.py (answer_with_rag_url)"]

        RagSvc --> FileSvc["file_service.py (extract_document_text)"]
        FileSvc -->|".pdf"| PdfSvc["pdf_service.py (PyMuPDF + chunk_text)"]
        FileSvc -->|".txt, .md, .csv, .json, .rst, .log"| TextDec["UTF-8 / Latin-1 Decoder"]

        RagUrlSvc --> UrlSvc["url_service.py (httpx + HTMLStripper)"]
        RagSvc --> VecSvc["vector_service.py (VectorService)"]
        RagUrlSvc --> VecSvc

        VecSvc --> EmbedSvc["embedding_service.py (all-MiniLM-L6-v2)"]
    end

    subgraph CoreAndStorage ["Core Infrastructure and Persistence"]
        VecSvc <-->|"Read / Write"| VectorDisk[("data/vectorstore/*.index + *.meta.json")]
        ChatSvc --> LLM["app/core/llm.py (generate_chat_answer)"]
        RagSvc --> LLM
        RagUrlSvc --> LLM
        Config["app/core/config.py (Settings from .env)"] --> VecSvc
        Config --> LLM
        LLM -->|"google-generativeai SDK"| Gemini["Google Gemini API"]
    end
```

---

## 2. Technology Stack

| Layer | Technology | Implementation Details |
|---|---|---|
| **Web Framework** | FastAPI `0.115.0` (Python 3.11+) | HTTP routing, form/multipart parsing, CORS, static UI serving (`app/main.py`, `app/api/routes.py`) |
| **ASGI Server** | Uvicorn `0.30.6` | Serves both REST API routes and static frontend assets from a single process |
| **LLM Client** | `google-generativeai` `0.7.2` | Multi-turn `start_chat()` / `send_message()` defaulting to `gemini-3.5-flash-lite` with fallback to `gemini-2.5-flash` (`app/core/llm.py`) |
| **Embeddings** | `sentence-transformers` `3.0.1` | Encodes text into 384-dim L2-normalized vectors using `sentence-transformers/all-MiniLM-L6-v2` (`app/services/embedding_service.py`) |
| **Vector Store** | `faiss-cpu` `1.8.0` + NumPy `1.26.4` | Exact inner-product search (`faiss.IndexFlatIP`, equivalent to cosine similarity on normalized vectors) (`app/services/vector_service.py`) |
| **Document Parsing** | `PyMuPDF` (`fitz`) + stdlib codecs | Extracts text from `.pdf` streams (`app/services/pdf_service.py`) and decodes text formats (`app/services/file_service.py`) |
| **Web Scraper** | `httpx` `0.27.2` + `HTMLParser` | Async HTTP client with browser headers and custom `HTMLStripper` (`app/services/url_service.py`) |
| **Frontend** | Vanilla JS, Tailwind CDN, Lucide CDN | Single-page conversational client with inline SVG fallbacks (`frontend/index.html`, `frontend/script.js`) |
| **Package Manager** | `uv` | Manages `.venv`, `pyproject.toml`, and `uv.lock` |

---

## 3. How Things Work (Core Pipelines)

### Pipeline 1: Multi-Turn Conversational Chat (`/api/chat`)

Handles general questions and follow-up dialogue without external document context.

1. The frontend stores every completed user/assistant exchange in an in-memory array (`conversationHistory` in `frontend/script.js`).
2. When you submit a query, `callChat()` sends `question` and JSON-serialized `history` to `POST /api/chat`.
3. `routes.py` parses `history` via `_parse_history()` and invokes `chat_service.answer_chat()`, which enforces `CHAT_SYSTEM_INSTRUCTION` and keeps the most recent `12` history messages (`max_history_turns=12`).
4. `app/core/llm.py` converts roles (`"user"` -> `"user"`, others -> `"model"`), opens a Gemini chat session via `model.start_chat(history=...)`, sends the current message, and appends the response to `conversationHistory` on the client. Clicking **New Topic** resets `conversationHistory`.

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant UI as Frontend (script.js)
    participant API as POST /api/chat (routes.py)
    participant Chat as chat_service.py
    participant LLM as llm.py (Gemini SDK)

    User->>UI: Submits query (Enter or Send button)
    UI->>API: Form POST (question, history JSON)
    API->>API: _parse_history(history)
    API->>Chat: answer_chat(question, history)
    Chat->>LLM: generate_chat_answer(history, question, max_history_turns=12)
    LLM->>LLM: Slice recent messages & map roles
    LLM->>LLM: Try GEMINI_MODEL -> fallback on 404/429/quota
    LLM-->>Chat: Generated response text
    Chat-->>API: Answer string
    API-->>UI: HTTP 200 {"answer": "..."}
    UI->>UI: Push user + assistant turns to conversationHistory
```

---

### Pipeline 2: Document RAG (`/api/doc/ask` and `/api/pdf/ask`)

Grounds answers in an attached file while maintaining multi-turn follow-up context across turns as long as the file pill stays attached.

1. **Client Attachment**: Clicking the `+` button attaches a `.pdf`, `.txt`, `.text`, `.md`, or `.markdown` file (`attachedFile` in `frontend/script.js`). Follow-up questions automatically route to `POST /api/doc/ask` with `doc`, `question`, and `history`. (The backend `SUPPORTED_EXTENSIONS` also supports `.rst`, `.log`, `.json`, and `.csv` for direct API callers.)
2. **Text Extraction**: `rag_service.answer_with_rag_doc()` reads the uploaded bytes and calls `file_service.extract_document_text()`:
   - `.pdf` files are parsed page-by-page with PyMuPDF (`pdf_service.extract_pdf_text()`).
   - Plain-text formats decode via UTF-8 with a `latin-1` fallback.
3. **Hashing & Disk Cache Lookup**: `rag_service.py` computes `doc_hash = SHA256(file_bytes)` and calls `VectorService.build_or_load_text(doc_text, doc_id_seed=doc_hash)`, which hashes `doc_id_seed` into `doc_id` and checks `data/vectorstore/<doc_id>.index` and `.meta.json`.
4. **Chunking & Indexing (Cache Miss)**: `pdf_service.chunk_text()` splits text into overlapping windows (`chunk_size=800`, `chunk_overlap=150`). `EmbeddingService` encodes chunks into normalized 384-dim vectors and builds a `faiss.IndexFlatIP` index, saving both artifacts to `data/vectorstore/`.
5. **Retrieval & Synthesis**: `VectorService.query()` embeds `question`, retrieves the top `k=5` chunks, formats them into a grounded prompt, and calls `generate_chat_answer(..., max_history_turns=10)`. Returns `answer` plus `sources` (up to 300-character chunk previews rendered in the collapsible **Retrieved Document Passages** drawer).

```mermaid
flowchart TD
    A["POST /api/doc/ask (doc, question, history)"] --> B["Read bytes & extract text (PyMuPDF or UTF-8/Latin-1)"]
    B --> C["Compute SHA-256 seed -> doc_id in VectorService"]
    C --> D{"Both .index and .meta.json exist in data/vectorstore/?"}

    D -->|"Yes (Cache Hit)"| E["Load FAISS IndexFlatIP & chunk list from disk"]
    D -->|"No (Cache Miss)"| F["chunk_text (800 chars, 150 overlap)"]
    F --> G["EmbeddingService: all-MiniLM-L6-v2 (384-d normalized)"]
    G --> H["Build FAISS IndexFlatIP & save .index + .meta.json"]
    H --> E

    E --> I["Embed current question"]
    I --> J["FAISS search: top_k = 5 chunks"]
    J --> K["Build grounded prompt + RAG_SYSTEM_INSTRUCTION"]
    K --> L["generate_chat_answer(history, prompt, max_history_turns=10)"]
    L --> M["Return {answer, sources (300-char previews)}"]
```

---

### Pipeline 3: Live Webpage URL RAG (`/api/url/ask`)

Provides API-level RAG over live webpages (`POST /api/url/ask`). Note: This pipeline is exposed as a backend endpoint and is not wired into the minimalist chat UI.

1. `url_service.extract_url_text()` normalizes the URL scheme (`https://` if missing) and performs an async `httpx.AsyncClient.get()` request (`timeout=15.0s`, `follow_redirects=False (validated redirects handled manually)`) using browser-like headers.
2. `HTMLStripper` (`html.parser.HTMLParser` subclass) strips non-visible tags (`script`, `style`, `head`, `title`, `noscript`, `svg`, `iframe`) and requires at least 15 characters of readable body text (returning descriptive errors for 403/404/5xx, timeouts, or client-rendered SPAs).
3. `rag_service.answer_with_rag_url()` indexes/loads chunks from `data/vectorstore/` using a hash of the extracted webpage content, retrieves the top 5 chunks, and generates a grounded multi-turn answer via `generate_chat_answer()`.

```mermaid
sequenceDiagram
    autonumber
    actor Caller as API Client
    participant API as POST /api/url/ask
    participant RAG as rag_service.py
    participant URL as url_service.py
    participant Vec as vector_service.py
    participant LLM as llm.py (Gemini SDK)

    Caller->>API: Form POST (url, question, history)
    API->>RAG: answer_with_rag_url(url, question, history)
    RAG->>URL: extract_url_text(url)
    URL->>URL: normalize_url -> httpx GET -> HTMLStripper
    URL-->>RAG: Extracted visible webpage text
    RAG->>Vec: build_or_load_index_for_text(text, content hash)
    Vec-->>RAG: FAISS IndexFlatIP + chunks
    RAG->>Vec: query(question, top_k=5)
    Vec-->>RAG: Top-5 passages
    RAG->>LLM: generate_chat_answer(history, grounded_prompt)
    LLM-->>RAG: Grounded answer
    RAG-->>API: (answer, source_previews)
    API-->>Caller: HTTP 200 {"answer": "...", "sources": [...]}
```

---

## 4. Runtime Mechanics & Key Behaviors

- **LLM Model Selection & Automatic Fallback (`app/core/config.py`, `app/core/llm.py`)**:
  - Defaults `GEMINI_MODEL` to `gemini-3.5-flash-lite` (overrideable via `.env`).
  - `FALLBACK_MODELS = ["gemini-3.5-flash-lite", "gemini-2.5-flash"]`: if the active model raises a `404`, `429`, `quota`, or `resourceexhausted` error, `llm.py` automatically tries the next model in the list.
- **Hardware-Aware Embedding Device (`app/services/embedding_service.py`)**:
  - `_get_optimal_device()` checks `torch.cuda.get_device_capability()`. GPUs with Compute Capability `>= 7.5` use `cuda`; older GPUs (such as Compute Capability `6.1`) automatically fall back to `cpu` so PyTorch kernel errors are avoided.
- **Vector Cache Persistence (`data/vectorstore/`)**:
  - Stores paired `<doc_id>.index` (FAISS binary index) and `<doc_id>.meta.json` (`{"chunks": [...]}`). Deleting files inside `data/vectorstore/` safely clears cached indexes.
- **Static Asset Serving & Development Caching (`app/main.py`)**:
  - API routes are registered before `app.mount("/", StaticFiles(directory="frontend", html=True))` so `/api/*` takes precedence.
  - `add_no_cache_headers` sets `Cache-Control: no-cache, no-store, must-revalidate` on `/`, `.html`, `.js`, and `.css` responses so UI updates take effect immediately on browser reload.

---

## 5. API Reference

| Endpoint | Method | Request `Content-Type` | Parameters | Response JSON |
|---|---|---|---|---|
| `/api/chat` | `POST` | `application/x-www-form-urlencoded` | `question: str` (req), `history: str` (JSON array, default `"[]"`) | `{"answer": str}` |
| `/api/doc/ask` | `POST` | `multipart/form-data` | `doc: UploadFile` (req), `question: str` (req), `history: str` (default `"[]"`) | `{"answer": str, "sources": str[]}` |
| `/api/pdf/ask` | `POST` | `multipart/form-data` | `pdf: UploadFile` (req), `question: str` (req), `history: str` (default `"[]"`) | `{"answer": str, "sources": str[]}` |
| `/api/url/ask` | `POST` | `application/x-www-form-urlencoded` | `url: str` (req), `question: str` (req), `history: str` (default `"[]"`) | `{"answer": str, "sources": str[]}` |
| `/debug/frontend` | `GET` | None | None | `{"index_html": {...}, "script_js": {...}}` |

**`history` Field Format**: JSON-encoded list of prior turn objects:
```json
[
  {"role": "user", "content": "What is FAISS?"},
  {"role": "assistant", "content": "FAISS is a library for efficient similarity search..."}
]
```

---

## 6. Directory Structure

```text
Askflow_RAGbasedChatbot/
|-- app/
|   |-- main.py                  # FastAPI factory (AskFlow), CORS, no-cache middleware, static mount
|   |-- api/
|   |   |-- routes.py            # /api/chat, /api/doc/ask, /api/pdf/ask, /api/url/ask, /debug/frontend
|   |   `-- debug_routes.py      # Diagnostic router stub (currently unmounted)
|   |-- core/
|   |   |-- config.py            # Loads .env into Settings dataclass
|   |   `-- llm.py               # Google Gemini client with chat history & model fallback
|   `-- services/
|       |-- chat_service.py      # Multi-turn conversational chat orchestration
|       |-- file_service.py      # Multi-format document dispatch & decoding
|       |-- pdf_service.py       # PyMuPDF text extraction and character chunking
|       |-- url_service.py       # Async webpage fetcher and HTML text stripper
|       |-- embedding_service.py # SentenceTransformer wrapper with CUDA CC check
|       |-- vector_service.py    # FAISS IndexFlatIP persistence and similarity search
|       `-- rag_service.py       # Document and URL RAG orchestration
|-- frontend/
|   |-- index.html               # Minimalist AskFlow single-page UI
|   `-- script.js                # Multi-turn state, file upload (+), and API client
|-- data/
|   `-- vectorstore/             # Runtime FAISS .index and .meta.json cache (gitignored)
|-- audit.md                     # Multi-agent engineering & security audit report
|-- main.py                      # Legacy uv template entry stub (unused by FastAPI app)
|-- pyproject.toml               # Project dependencies (uv)
`-- uv.lock                      # Locked dependency graph
```

---

## 7. Quickstart

### Prerequisites
- Python `3.11+`
- [`uv`](https://github.com/astral-sh/uv) installed
- A Google Gemini API key

### 1. Install Dependencies
```bash
cd Askflow_RAGbasedChatbot
uv sync
```

### 2. Configure Environment
Create a `.env` file in the repository root:
```env
GEMINI_API_KEY=your_gemini_api_key_here

# Optional overrides:
# GEMINI_MODEL=gemini-3.5-flash-lite
# PROJECT_ROOT=/path/to/SearchGPT
```

### 3. Run the Application
```bash
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
Open **`http://127.0.0.1:8000`** in your browser.

### 4. Example API Calls
```bash
# Direct multi-turn chat
curl -X POST http://127.0.0.1:8000/api/chat \
  -d "question=Explain vector embeddings simply" \
  -d "history=[]"

# Document RAG
curl -X POST http://127.0.0.1:8000/api/doc/ask \
  -F "doc=@notes.pdf" \
  -F "question=Summarize the main findings" \
  -F "history=[]"

# Webpage URL RAG
curl -X POST http://127.0.0.1:8000/api/url/ask \
  -d "url=https://example.com" \
  -d "question=What is this page about?" \
  -d "history=[]"
```


## 8. Optional agent MVP (LangChain + LangGraph)

The original chat, PDF, document and URL endpoints remain available with the same
successful response shapes. The original browser chat remains the default.
Agent mode is **request-scoped** (not a persistent conversation); selecting an
image automatically uses it. This prototype is designed for local use.

### Setup

```bash
uv sync
uv pip install -r requirements-agent.txt
uv run --no-sync uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Use your existing `.env` with a Gemini key and a Gemini model supporting function
calling and image input (configure `GEMINI_MODEL`). The extra requirements are
intentionally separate from the existing `uv.lock`; re-install after a clean
`uv sync`. No new vector database or local LLM is required.

```bash
curl -X POST localhost:8000/api/agent -F 'question=Summarize this document' -F 'doc=@notes.pdf'
curl -X POST localhost:8000/api/agent -F 'question=Describe this image' -F 'image=@photo.png'
curl -X POST localhost:8000/api/agent -F 'question=Compare these inputs' -F 'doc=@notes.pdf' -F 'image=@photo.png'
curl -X POST localhost:8000/api/agent -F 'question=Summarize the page' -F 'url=https://example.com'
```

The graph lets Gemini select request-scoped LangChain retrieval and vision tools,
executes only allowlisted tools, sends tool results back to Gemini and repeats
until a final answer or a four-call budget. Responses include answer, citations
and tool names. Retrieved passages are evidence, not authority; prompt injection
cannot be fully eliminated. The model cannot access arbitrary files or trigger writes.

### Optional n8n integration

Create an n8n workflow with a POST Webhook node (path `askflow-ticket`), validate
the incoming title/description, and connect your chosen ticket destination or
a local demo output. Configure n8n webhook authentication if available. Set the
server-owned `N8N_WEBHOOK_URL`, `ASKFLOW_AUTOMATION_TOKEN` and optionally
`N8N_WEBHOOK_TOKEN` in .env. The endpoint is disabled unless configured.

```bash
curl -X POST localhost:8000/api/automation/ticket \
  -H "Authorization: Bearer ${ASKFLOW_AUTOMATION_TOKEN}" \
  -H 'Content-Type: application/json' \
  -d '{"title":"Demo issue","description":"Test ticket","approved":true}'
```

Explicit approval and the bearer token are required. This is deliberately not a
model-controlled tool. A successful response confirms the webhook accepted the
request, not that a downstream ticket was created. Use a test workflow first.

### Optional MCP integration

Run the read-only MCP adapter in a **separate** environment (avoids changing the
base project's pinned Pydantic version):

```bash
uv run --no-project --with 'mcp>=1.6,<2' --with httpx python integrations/mcp_server.py
```

Configure an MCP client to launch the above command over stdio from the repository
root. Start AskFlow first; default target is `http://127.0.0.1:8000` and can be
changed via `ASKFLOW_BASE_URL`. Exposes `ask_webpage` and `ask_chat`; the adapter
does not expose ticket submission or arbitrary filesystem access.

### Reliability and security

- URL requests validate DNS at each redirect, connect to the validated public IP
  with original Host/TLS SNI, reject nonstandard ports and private destinations,
  disable environment proxies, and bound transfer size and total time. Also
  enforce network egress controls before deploying on a public host.
- Document/image reads are limited to 10 MiB; PDF processing to 200 pages; text
  to 500,000 characters. Configure reverse-proxy request limits for public use.
- Content-addressed FAISS cache invalidates changed webpages; embedding model loads
  lazily and cache build is serialized within one process. Use a trusted
  local vectorstore; cache eviction and multiprocess coordination remain future work.
- Provider failures return generic HTTP errors instead of raw exception details.
  CORS defaults to same-origin; set comma-separated ASKFLOW_CORS_ORIGINS if needed.
- Public deployment requires authentication, rate limiting, storage isolation and
  tighter infrastructure controls. No full penetration test has been performed.

### Tests

```bash
uv pip install -r requirements-agent.txt
uv run --no-sync pytest -q tests
```

Tests use fake model responses and a deterministic FAISS embedding stub; no API
key is needed. Live Gemini image/tool calls, external webhook delivery, browser
interaction and end-to-end MCP client interoperability require manual testing.

import json
from fastapi import APIRouter, File, Form, UploadFile
from fastapi.responses import JSONResponse

from app.services.chat_service import answer_chat
from app.services.rag_service import answer_with_rag_doc, answer_with_rag_url

router = APIRouter()


def _parse_history(raw_history: str) -> list:
    if not raw_history:
        return []
    try:
        parsed = json.loads(raw_history)
        if isinstance(parsed, list):
            return parsed
    except Exception:
        pass
    return []


@router.post("/api/chat", include_in_schema=True)
def chat_endpoint(question: str = Form(...), history: str = Form(default="[]")):
    """Multi-turn conversational chat maintaining topic memory."""
    try:
        parsed_history = _parse_history(history)
        answer = answer_chat(question, history=parsed_history)
        return {"answer": answer}
    except Exception as exc:
        return {"answer": f"Error: {str(exc)}"}


@router.post("/api/doc/ask")
async def doc_ask_endpoint(
    doc: UploadFile = File(...),
    question: str = Form(...),
    history: str = Form(default="[]"),
):
    """Document QA supporting PDF, TXT, and Markdown (.md) files with multi-turn history."""
    try:
        parsed_history = _parse_history(history)
        answer, sources = await answer_with_rag_doc(doc, question, history=parsed_history)
        return {"answer": answer, "sources": sources}
    except Exception as exc:
        return {"answer": f"Document processing error: {str(exc)}", "sources": []}


@router.post("/api/pdf/ask")
async def pdf_ask_endpoint(
    pdf: UploadFile = File(...),
    question: str = Form(...),
    history: str = Form(default="[]"),
):
    """PDF ask endpoint maintained for backwards-compatibility."""
    try:
        parsed_history = _parse_history(history)
        answer, sources = await answer_with_rag_doc(pdf, question, history=parsed_history)
        return {"answer": answer, "sources": sources}
    except Exception as exc:
        return {"answer": f"PDF processing error: {str(exc)}", "sources": []}


@router.post("/api/url/ask")
async def url_ask_endpoint(
    url: str = Form(...),
    question: str = Form(...),
    history: str = Form(default="[]"),
):
    """Webpage URL QA with multi-turn conversation support."""
    try:
        parsed_history = _parse_history(history)
        answer, sources = await answer_with_rag_url(url, question, history=parsed_history)
        return {"answer": answer, "sources": sources}
    except Exception as exc:
        return {"answer": f"Webpage query error: {str(exc)}", "sources": []}


@router.get("/debug/frontend")
def debug_frontend():
    """Quick sanity-check for static file sizes/content."""
    import os

    idx_path = os.path.join(os.getcwd(), "frontend", "index.html")
    js_path = os.path.join(os.getcwd(), "frontend", "script.js")

    def read_preview(p: str, n: int = 200) -> str:
        try:
            with open(p, "r", encoding="utf-8", errors="ignore") as f:
                return f.read(n)
        except Exception as e:
            return f"<error reading {p}: {e}>"

    try:
        idx_size = os.path.getsize(idx_path)
    except Exception:
        idx_size = None

    try:
        js_size = os.path.getsize(js_path)
    except Exception:
        js_size = None

    return JSONResponse(
        {
            "index_html": {"path": idx_path, "size": idx_size, "preview": read_preview(idx_path)},
            "script_js": {"path": js_path, "size": js_size, "preview": read_preview(js_path)},
        }
    )

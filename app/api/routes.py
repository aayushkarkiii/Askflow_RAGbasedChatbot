import json
import logging
from fastapi import APIRouter, File, Form, UploadFile, HTTPException
from fastapi.responses import JSONResponse

from app.services.chat_service import answer_chat
from app.services.rag_service import answer_with_rag_doc, answer_with_rag_url

router = APIRouter()
logger = logging.getLogger(__name__)


def _parse_history(raw_history: str) -> list:
    if not raw_history or len(raw_history) > 100_000:
        return []
    try:
        parsed = json.loads(raw_history)
        if isinstance(parsed, list):
            return [m for m in parsed[-12:] if isinstance(m, dict)
                    and m.get("role") in ("user", "assistant")
                    and isinstance(m.get("content"), str) and len(m["content"]) <= 8000]
    except Exception:
        pass
    return []


@router.post("/api/chat", include_in_schema=True)
def chat_endpoint(question: str = Form(..., min_length=1, max_length=4000), history: str = Form(default="[]")):
    """Multi-turn conversational chat maintaining topic memory."""
    try:
        parsed_history = _parse_history(history)
        answer = answer_chat(question, history=parsed_history)
        return {"answer": answer}
    except ValueError:
        raise HTTPException(422, "Invalid or unreadable input.")
    except Exception as exc:
        logger.warning("AskFlow /api/chat request failed (%s)", type(exc).__name__)
        raise HTTPException(502, "Provider or processing failed.")


@router.post("/api/doc/ask")
async def doc_ask_endpoint(
    doc: UploadFile = File(...),
    question: str = Form(..., min_length=1, max_length=4000),
    history: str = Form(default="[]"),
):
    """Document QA supporting PDF, TXT, and Markdown (.md) files with multi-turn history."""
    try:
        parsed_history = _parse_history(history)
        answer, sources = await answer_with_rag_doc(doc, question, history=parsed_history)
        return {"answer": answer, "sources": sources}
    except ValueError:
        raise HTTPException(422, "Invalid or unreadable input.")
    except Exception as exc:
        logger.warning("AskFlow /api/doc/ask request failed (%s)", type(exc).__name__)
        raise HTTPException(502, "Provider or processing failed.")


@router.post("/api/pdf/ask")
async def pdf_ask_endpoint(
    pdf: UploadFile = File(...),
    question: str = Form(..., min_length=1, max_length=4000),
    history: str = Form(default="[]"),
):
    """PDF ask endpoint maintained for backwards-compatibility."""
    try:
        parsed_history = _parse_history(history)
        answer, sources = await answer_with_rag_doc(pdf, question, history=parsed_history)
        return {"answer": answer, "sources": sources}
    except ValueError:
        raise HTTPException(422, "Invalid or unreadable input.")
    except Exception as exc:
        logger.warning("AskFlow /api/pdf/ask request failed (%s)", type(exc).__name__)
        raise HTTPException(502, "Provider or processing failed.")


@router.post("/api/url/ask")
async def url_ask_endpoint(
    url: str = Form(..., max_length=2048),
    question: str = Form(..., min_length=1, max_length=4000),
    history: str = Form(default="[]"),
):
    """Webpage URL QA with multi-turn conversation support."""
    try:
        parsed_history = _parse_history(history)
        answer, sources = await answer_with_rag_url(url, question, history=parsed_history)
        return {"answer": answer, "sources": sources}
    except ValueError:
        raise HTTPException(422, "Invalid or unreadable input.")
    except Exception as exc:
        logger.warning("AskFlow /api/url/ask request failed (%s)", type(exc).__name__)
        raise HTTPException(502, "Provider or processing failed.")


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
            return "<unavailable>"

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
            "index_html": {"path": "frontend/index.html", "size": idx_size, "preview": read_preview(idx_path)},
            "script_js": {"path": "frontend/script.js", "size": js_size, "preview": read_preview(js_path)},
        }
    )


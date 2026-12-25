"""Opt-in agent and explicitly approved automation endpoints."""
import hmac
import io
import logging
import os

import httpx
from fastapi import APIRouter, File, Form, Header, HTTPException, UploadFile
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from app.services.file_service import extract_document_text
from app.services.rag_service import read_upload
from app.services.url_service import extract_url_text

router = APIRouter()
logger = logging.getLogger(__name__)


def decode_image(raw: bytes):
    from PIL import Image
    try:
        with Image.open(io.BytesIO(raw)) as img:
            if img.format not in {"JPEG", "PNG", "WEBP"} or img.width * img.height > 16_000_000:
                raise ValueError("Use a JPEG, PNG or WebP image under 16 megapixels.")
            img.load()
            return img.convert("RGB")
    except Image.DecompressionBombError as exc:
        raise ValueError("Image exceeds safe dimensions.") from exc


@router.post("/api/agent")
async def agent_endpoint(question: str = Form(..., min_length=1, max_length=4000),
                         doc: UploadFile | None = File(None),
                         image: UploadFile | None = File(None),
                         url: str | None = Form(None, max_length=2048)):
    if not question.strip() or (doc and url):
        raise HTTPException(422, "Enter a question and at most one text source.")
    try:
        from app.agents.graph import run_agent
    except ImportError:
        raise HTTPException(503, "Install requirements-agent.txt to enable the agent.")
    try:
        text, source, picture = "", "attachment", None
        if doc:
            source = doc.filename or "attachment.txt"
            text = await run_in_threadpool(extract_document_text, source, await read_upload(doc))
        if url:
            source = url
            text = await extract_url_text(url)
        if len(text) > 500_000:
            raise ValueError("Extracted text exceeds 500,000 characters.")
        if image:
            try:
                picture = await run_in_threadpool(decode_image, await read_upload(image))
            except (OSError, ValueError) as exc:
                raise HTTPException(422, "Invalid or oversized image.") from exc
        return await run_in_threadpool(run_agent, question, text, source, picture)
    except HTTPException:
        raise
    except ValueError:
        raise HTTPException(422, "Invalid or unreadable input.")
    except Exception as exc:
        logger.warning("Agent execution failed (%s)", type(exc).__name__)
        raise HTTPException(502, "Agent provider or retrieval failed.")


class Ticket(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1, max_length=4000)
    approved: bool = False


@router.post("/api/automation/ticket")
async def submit_ticket(ticket: Ticket, authorization: str = Header(default="")):
    """Explicit human/API confirmation only; never callable by model tools."""
    token = os.getenv("ASKFLOW_AUTOMATION_TOKEN", "")
    webhook = os.getenv("N8N_WEBHOOK_URL", "")
    if not token or not webhook:
        raise HTTPException(503, "Automation is not configured.")
    if not hmac.compare_digest(authorization.encode(), f"Bearer {token}".encode()):
        raise HTTPException(401, "Authorization required.")
    if not ticket.approved:
        raise HTTPException(403, "Explicit approval required.")
    try:
        headers = {}
        if secret := os.getenv("N8N_WEBHOOK_TOKEN"):
            headers["Authorization"] = f"Bearer {secret}"
        async with httpx.AsyncClient(timeout=15, follow_redirects=False, trust_env=False) as client:
            response = await client.post(webhook, json=ticket.model_dump(exclude={"approved"}), headers=headers)
            response.raise_for_status()
    except httpx.HTTPError as exc:
        logger.warning("Automation delivery failed (%s)", type(exc).__name__)
        raise HTTPException(502, "Automation delivery failed.")
    return {"status": "submitted"}

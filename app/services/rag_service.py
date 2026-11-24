import hashlib
from pathlib import Path
from typing import List, Optional, Tuple

from fastapi import UploadFile

from app.core.llm import generate_chat_answer
from app.services.file_service import extract_document_text
from app.services.vector_service import build_or_load_index_for_text, vector_service_singleton

RAG_SYSTEM_INSTRUCTION = (
    "You are AskFlow, an AI assistant providing factual, grounded responses based on attached document context. "
    "Maintain conversational context across multi-turn follow-up questions while staying strictly faithful to the document."
)


async def answer_with_rag_doc(
    file: UploadFile,
    question: str,
    history: Optional[List[dict]] = None,
) -> Tuple[str, List[str]]:
    """Answer questions grounded in an uploaded document (PDF, TXT, MD) preserving conversational history."""
    try:
        file_bytes = await file.read()
        filename = file.filename or "document.txt"

        doc_text = extract_document_text(filename, file_bytes)
        if not doc_text or not doc_text.strip():
            return f"The uploaded document '{filename}' contains no extractable text.", []

        # Use SHA-256 hash of the file bytes as deterministic cache key
        doc_hash = hashlib.sha256(file_bytes).hexdigest()

        # Build or load FAISS index and chunk metadata
        _doc_id, index, chunks = build_or_load_index_for_text(doc_text, doc_id_seed=doc_hash)
        if not chunks:
            return f"The document '{filename}' produced no readable text chunks.", []

        # Retrieve top-k relevant chunks based on the current query
        contexts = vector_service_singleton.query(question, index, chunks, top_k=5)
        context_block = "\n\n---\n\n".join(contexts)

        ext = Path(filename).suffix.lower().lstrip(".")
        doc_type = ext.upper() if ext else "Document"

        prompt = (
            f"Context from {doc_type} '{filename}':\n{context_block}\n\n"
            f"Question: {question}\n\n"
            "Instructions: Answer accurately using the provided document context and prior conversation on this topic. "
            "Keep the answer concise, structured, and factual."
        )

        answer = generate_chat_answer(
            history=history or [],
            current_message=prompt,
            system_instruction=RAG_SYSTEM_INSTRUCTION,
            max_history_turns=10,
        )

        sources = [c[:300].replace("\n", " ").strip() + ("..." if len(c) > 300 else "") for c in contexts]
        return answer, sources
    except Exception as exc:
        return f"Error processing document: {str(exc)}", []


async def answer_with_rag(
    pdf: UploadFile,
    question: str,
    history: Optional[List[dict]] = None,
) -> Tuple[str, List[str]]:
    """Legacy wrapper for PDF ask endpoint, supporting any document format and conversation history."""
    return await answer_with_rag_doc(pdf, question, history=history)


async def answer_with_rag_url(
    url: str,
    question: str,
    history: Optional[List[dict]] = None,
) -> Tuple[str, List[str]]:
    """Answer questions grounded in live webpage content fetched from a URL with conversation history."""
    from app.services.url_service import extract_url_text

    try:
        url_text = await extract_url_text(url)
    except ValueError as exc:
        return (
            f"Could not fetch content from '{url}':\n\n{str(exc)}",
            [],
        )
    except Exception as exc:
        return (
            f"Unexpected error while fetching '{url}': {str(exc)}",
            [],
        )

    # Build or load index for this webpage
    try:
        _doc_id, index, chunks = build_or_load_index_for_text(url_text, doc_id_seed=url)
        if not chunks:
            return (
                f"The webpage at '{url}' was fetched, but produced no indexable text chunks.",
                [],
            )

        # Retrieve relevant chunks
        contexts = vector_service_singleton.query(question, index, chunks, top_k=5)
        context_block = "\n\n---\n\n".join(contexts)

        prompt = (
            f"Webpage Context from '{url}':\n{context_block}\n\n"
            f"Question: {question}\n\n"
            "Instructions: Answer using the provided webpage context and prior conversation on this topic. "
            "If the context is insufficient, state that clearly."
        )

        answer = generate_chat_answer(
            history=history or [],
            current_message=prompt,
            system_instruction=RAG_SYSTEM_INSTRUCTION,
            max_history_turns=10,
        )
        sources = [c[:300].replace("\n", " ").strip() + ("..." if len(c) > 300 else "") for c in contexts]
        return answer, sources
    except Exception as exc:
        return f"Error analyzing webpage content: {str(exc)}", []

from typing import List

import pymupdf as fitz


def extract_pdf_text(pdf_bytes: bytes) -> str:
    parts: List[str] = []
    with fitz.open(stream=pdf_bytes, filetype="pdf") as doc:
        if len(doc) > 200:
            raise ValueError("PDF exceeds 200 pages.")
        for page in doc:
            text = (page.get_text("text") or "").strip()
            if text:
                parts.append(text)
    return "\n\n".join(parts).strip()


def chunk_text(text: str, chunk_size: int = 800, chunk_overlap: int = 150) -> List[str]:
    # Simple character-based chunking (prototype-friendly)
    if not text:
        return []

    chunks: List[str] = []
    start = 0
    while start < len(text):
        end = min(len(text), start + chunk_size)
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end == len(text):
            break
        start = end - chunk_overlap
        if start < 0:
            start = 0
    return chunks



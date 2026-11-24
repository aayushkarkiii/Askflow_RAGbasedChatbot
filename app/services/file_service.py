import os
from pathlib import Path
from typing import Set

from fastapi import UploadFile

SUPPORTED_EXTENSIONS: Set[str] = {
    ".pdf",
    ".txt",
    ".text",
    ".md",
    ".markdown",
    ".rst",
    ".log",
    ".json",
    ".csv",
}


def is_supported_document(filename: str) -> bool:
    """Check if the given filename has a supported document extension."""
    ext = Path(filename).suffix.lower()
    return ext in SUPPORTED_EXTENSIONS


def extract_document_text(filename: str, file_bytes: bytes) -> str:
    """Extract clean text content from PDF, TXT, Markdown, and related text documents."""
    ext = Path(filename).suffix.lower()

    if ext == ".pdf":
        from app.services.pdf_service import extract_pdf_text
        return extract_pdf_text(file_bytes)

    if ext in {".txt", ".text", ".md", ".markdown", ".rst", ".log", ".json", ".csv"}:
        try:
            return file_bytes.decode("utf-8").strip()
        except UnicodeDecodeError:
            return file_bytes.decode("latin-1", errors="replace").strip()

    # Attempt utf-8 decoding as fallback for unrecognized extensions
    try:
        decoded = file_bytes.decode("utf-8").strip()
        if decoded:
            return decoded
    except Exception:
        pass

    raise ValueError(
        f"Unsupported or unreadable file format '{ext}'. Supported formats: PDF, TXT, Markdown (.md)."
    )


def save_upload_to_disk(upload: UploadFile, dest_dir: str) -> str:
    os.makedirs(dest_dir, exist_ok=True)
    suffix = Path(upload.filename).suffix
    stem = Path(upload.filename).stem or "upload"
    out_path = os.path.join(dest_dir, f"{stem}{suffix}")
    with open(out_path, "wb") as f:
        f.write(upload.file.read())
    return out_path

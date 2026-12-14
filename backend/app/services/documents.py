"""Reading uploaded documents (PDF, Word, Markdown, plain text) into text.

Resumes and study materials use the same reader. Each sets its own limits and messages through
`UploadRules`, because a two-page resume and a 200-page lecture pack fail in different ways.
"""
from __future__ import annotations

import io
import re
from dataclasses import dataclass

from fastapi import HTTPException


@dataclass(frozen=True)
class UploadRules:
    max_bytes: int
    too_large: str
    max_pdf_pages: int
    unsupported: str
    unreadable: str
    min_chars: int
    too_little_text: str
    max_chars: int
    # Mark PDF pages and Word headings with "## " so retrieval can split the text into sections.
    keep_structure: bool = False


def read_document(filename: str, data: bytes, rules: UploadRules) -> str:
    if len(data) > rules.max_bytes:
        raise HTTPException(413, rules.too_large)
    name = filename.lower()
    try:
        if name.endswith(".pdf") or data[:4] == b"%PDF":
            from pypdf import PdfReader
            pages = [(p.extract_text() or "") for p in PdfReader(io.BytesIO(data)).pages[: rules.max_pdf_pages]]
            if rules.keep_structure:
                text = "\n\n".join(f"## Page {i + 1}\n{t.strip()}" for i, t in enumerate(pages) if t.strip())
            else:
                text = "\n".join(pages)
        elif name.endswith(".docx"):
            from docx import Document
            lines = []
            for p in Document(io.BytesIO(data)).paragraphs:
                style = (p.style.name or "").lower() if p.style is not None else ""
                is_heading = rules.keep_structure and style.startswith("heading") and bool(p.text.strip())
                lines.append("## " + p.text if is_heading else p.text)
            text = "\n".join(lines)
        elif name.endswith((".txt", ".md")):
            text = data.decode("utf-8", errors="ignore")
        else:
            raise HTTPException(415, rules.unsupported)
    except HTTPException:
        raise
    except Exception:
        # pypdf and python-docx raise many different errors for damaged or exotic files.
        raise HTTPException(422, rules.unreadable)
    text = re.sub(r"[ \t]+", " ", text).strip()
    if len(text) < rules.min_chars:
        raise HTTPException(422, rules.too_little_text)
    return text[: rules.max_chars]

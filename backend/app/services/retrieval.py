"""Retrieval over course materials for the study chat.

Materials are split into sections ("## " headings) and paragraphs of at most ~900 characters, then ranked
with Okapi BM25. BM25 needs no model download or API call, works offline and is easy to explain; an
institute can swap in embeddings later behind the same `search` function.
"""
from __future__ import annotations

import math
import re
from collections import Counter

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ..models import CourseMaterial, MaterialChunk

STOP = set("""a an and are as at be by for from has have how i in into is it its of on or that the this to was what when
where which who why will with you your can do does did not we our use used using than then so if""".split())
MAX_CHARS = 900


def tokens(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    out = []
    for w in words:
        if w in STOP or len(w) < 2 and not w.isdigit():
            continue
        # light stemming so "reactors" matches "reactor" and "heated" matches "heat"
        for suf in ("ing", "ed", "es", "s"):
            if len(w) > 4 and w.endswith(suf):
                w = w[: -len(suf)]
                break
        out.append(w)
    return out


def split_sections(text: str) -> list[tuple[str, str]]:
    parts: list[tuple[str, str]] = []
    heading, buf = "", []
    for line in text.splitlines():
        if line.startswith("## ") or line.startswith("# "):
            if "".join(buf).strip():
                parts.append((heading, "\n".join(buf).strip()))
            heading, buf = line.lstrip("# ").strip(), []
        else:
            buf.append(line)
    if "".join(buf).strip():
        parts.append((heading, "\n".join(buf).strip()))
    chunks: list[tuple[str, str]] = []
    for h, body in parts:
        if len(body) <= MAX_CHARS:
            chunks.append((h, body))
            continue
        cur = ""
        for para in re.split(r"\n\s*\n|(?<=\.)\s+(?=[A-Z])", body):
            if len(cur) + len(para) > MAX_CHARS and cur:
                chunks.append((h, cur.strip()))
                cur = ""
            cur += para + " "
        if cur.strip():
            chunks.append((h, cur.strip()))
    return chunks


def index_material(db: Session, m: CourseMaterial) -> int:
    db.execute(delete(MaterialChunk).where(MaterialChunk.material_id == m.id))
    n = 0
    for i, (h, body) in enumerate(split_sections(m.text)):
        db.add(MaterialChunk(material_id=m.id, course_id=m.course_id, idx=i, heading=h[:200], text=body))
        n += 1
    return n


def search(db: Session, course_id: int, query: str, k: int = 5) -> list[dict]:
    rows = db.execute(select(MaterialChunk, CourseMaterial.title, CourseMaterial.kind)
                      .join(CourseMaterial, CourseMaterial.id == MaterialChunk.material_id)
                      .where(MaterialChunk.course_id == course_id)).all()
    if not rows:
        return []
    q = tokens(query)
    if not q:
        return []
    docs = [tokens(c.heading + " " + c.heading + " " + c.text) for c, _, _ in rows]
    n = len(docs)
    avg = sum(len(d) for d in docs) / n
    df = Counter(t for d in docs for t in set(d))
    k1, b = 1.4, 0.75
    scored = []
    for (c, title, kind), d in zip(rows, docs):
        tf = Counter(d)
        s = 0.0
        for t in set(q):
            if t not in tf:
                continue
            idf = math.log(1 + (n - df[t] + 0.5) / (df[t] + 0.5))
            s += idf * tf[t] * (k1 + 1) / (tf[t] + k1 * (1 - b + b * len(d) / avg))
        if s > 0:
            scored.append((s, c, title, kind))
    scored.sort(key=lambda x: -x[0])
    top = scored[:k]
    best = top[0][0] if top else 0
    return [{"chunk_id": c.id, "material_id": c.material_id, "material": title, "kind": kind, "heading": c.heading,
             "text": c.text, "score": round(s, 2), "strong": s >= 0.45 * best and s >= 2.0} for s, c, title, kind in top]


def extract_upload(filename: str, data: bytes, max_bytes: int = 15 * 1024 * 1024) -> str:
    """Text from an uploaded study material: PDF, DOCX, Markdown or plain text."""
    import io

    from fastapi import HTTPException
    if len(data) > max_bytes:
        raise HTTPException(413, "Files up to 15 MB are supported")
    name = filename.lower()
    try:
        if name.endswith(".pdf") or data[:4] == b"%PDF":
            from pypdf import PdfReader
            reader = PdfReader(io.BytesIO(data))
            pages = [(p.extract_text() or "").strip() for p in reader.pages[:200]]
            text = "\n\n".join(f"## Page {i + 1}\n{t}" for i, t in enumerate(pages) if t)
        elif name.endswith(".docx"):
            from docx import Document
            doc = Document(io.BytesIO(data))
            lines = []
            for p in doc.paragraphs:
                style = (p.style.name or "").lower() if p.style is not None else ""
                lines.append(("## " + p.text) if style.startswith("heading") and p.text.strip() else p.text)
            text = "\n".join(lines)
        elif name.endswith((".txt", ".md")):
            text = data.decode("utf-8", errors="ignore")
        else:
            raise HTTPException(415, "Upload a PDF, Word (.docx), Markdown or text file. Export slides as PDF first.")
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(422, "Could not read this file. Try exporting it again as PDF.")
    text = re.sub(r"[ \t]+", " ", text).strip()
    if len(text) < 40:
        raise HTTPException(422, "No text was found in this file. Scanned pages need OCR first; upload a text-based PDF.")
    return text[:400_000]

"""Build the submission documentation (DOCX) from docs/DOCUMENTATION.md and docs/screenshots/.

Usage (from the repo root, with the backend venv):  python scripts/build_docs.py [out.docx]
Then export to PDF from Word (File > Save as > PDF) or:  soffice --headless --convert-to pdf dist/Campus_OS_Documentation.docx
Supports the Markdown subset used in DOCUMENTATION.md: #/##/### headings, paragraphs, "- " bullets,
"1. " numbered items, pipe tables, ``` code blocks, **bold** and `code` spans, and > quotes.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "docs" / "DOCUMENTATION.md"
SHOTS = ROOT / "docs" / "screenshots"
SAGE = RGBColor(0x3F, 0x6B, 0x3B)
INK = RGBColor(0x1F, 0x26, 0x20)
FONT = "Calibri"
MONO = "Consolas"

CAPTIONS = {
    "01-home": "Public site: the institute's home page", "02-admission": "Public site: B.Tech admission chances",
    "03-calendar": "Public site: academic calendar", "04-sign-in": "One sign-in page for every portal",
    "10-faculty-courses": "Professor: my courses", "11-faculty-risk": "Professor: students and risk with reasons",
    "12-faculty-marks": "Professor: marks grid", "13-faculty-grading": "Professor: relative grading curve",
    "14-faculty-materials": "Professor: study materials", "15-faculty-feedback": "Professor: anonymous feedback and AI summary",
    "16-faculty-isolation-404": "Isolation: a course the professor does not teach",
    "20-student-home": "Student: home", "21-student-course": "Student: course page",
    "22-student-study-chat": "Student: study chat beside the course notes", "23-student-question-review": "Student: question-wise review",
    "24-student-learning-plan": "Student: personalised learning plan with tutor", "25-student-progress": "Student: campus score and rankings",
    "26-student-opportunity": "Student: opportunity match", "27-student-fees": "Student: fees (test-mode payment)",
    "30-admin-overview": "Admin: institute overview", "31-admin-fees": "Admin: fees and waivers",
    "32-admin-admissions": "Admin: admissions", "33-admin-activities": "Admin: activities and awards",
    "34-admin-site": "Admin: institute website editor", "35-admin-mlops": "Admin: MLOps", "36-admin-reliability": "Admin: AI reliability",
}


def add_runs(par, text: str, size: float | None = None) -> None:
    """Render **bold** and `code` spans."""
    for part in re.split(r"(\*\*[^*]+\*\*|`[^`]+`)", text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            r = par.add_run(part[2:-2]); r.bold = True
        elif part.startswith("`") and part.endswith("`"):
            r = par.add_run(part[1:-1]); r.font.name = MONO; r.font.size = Pt(9.5)
        else:
            r = par.add_run(part)
        if size and not (part.startswith("`") and part.endswith("`")):
            r.font.size = Pt(size)


def shade(cell, hex_fill: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), hex_fill)
    tcPr.append(shd)


def add_table(doc: Document, rows: list[list[str]]) -> None:
    head, body = rows[0], [r for r in rows[1:] if not all(re.fullmatch(r":?-{3,}:?", c.strip()) for c in r)]
    t = doc.add_table(rows=1 + len(body), cols=len(head))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, cells in enumerate([head] + body):
        for j in range(len(head)):
            c = t.rows[i].cells[j]
            c.text = ""
            p = c.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            add_runs(p, cells[j].strip() if j < len(cells) else "", size=9)
            if i == 0:
                for r in p.runs:
                    r.bold = True
                shade(c, "E1EBDD")
    doc.add_paragraph()


def add_code(doc: Document, lines: list[str]) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.4)
    for i, line in enumerate(lines):
        r = p.add_run(line)
        r.font.name = MONO; r.font.size = Pt(8.5)
        if i < len(lines) - 1:
            r.add_break()


def add_screens(doc: Document) -> None:
    shots = sorted(SHOTS.glob("*-light.jpg"))
    for img in shots:
        key = img.name.removesuffix("-light.jpg")
        doc.add_picture(str(img), width=Cm(16))
        doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap = doc.add_paragraph(CAPTIONS.get(key, key))
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for r in cap.runs:
            r.italic = True; r.font.size = Pt(9)
    doc.add_paragraph("Dark-mode versions of every screen are in docs/screenshots/ (files ending in -dark.jpg).")


def build(out: Path) -> Path:
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    for side in ("left_margin", "right_margin"):
        setattr(sec, side, Cm(2.2))
    sec.top_margin = sec.bottom_margin = Cm(2)
    st = doc.styles["Normal"]
    st.font.name = FONT; st.font.size = Pt(11); st.font.color.rgb = INK
    st.paragraph_format.space_after = Pt(6)
    for name, size in (("Title", 26), ("Heading 1", 17), ("Heading 2", 13.5), ("Heading 3", 12)):
        s = doc.styles[name]
        s.font.name = FONT; s.font.size = Pt(size); s.font.bold = True; s.font.color.rgb = SAGE if name != "Title" else INK
        s.paragraph_format.space_before = Pt(14 if name != "Title" else 0); s.paragraph_format.space_after = Pt(6)
        s.paragraph_format.keep_with_next = True

    lines = SRC.read_text(encoding="utf-8").splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("```"):
            j = i + 1
            while j < len(lines) and not lines[j].startswith("```"):
                j += 1
            add_code(doc, lines[i + 1:j]); i = j + 1; continue
        if line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c for c in lines[i].strip().strip("|").split("|")]); i += 1
            add_table(doc, rows); continue
        if line.startswith("# "):
            doc.add_paragraph(line[2:].strip(), style="Title")
        elif line.startswith("## "):
            title = line[3:].strip()
            doc.add_paragraph(title, style="Heading 1")
            if title.endswith("Screenshots"):
                add_screens(doc)
                i += 1
                while i < len(lines) and not lines[i].startswith("## "):
                    i += 1  # the markdown list of screens is replaced by the images
                continue
        elif line.startswith("### "):
            doc.add_paragraph(line[4:].strip(), style="Heading 2")
        elif re.match(r"^\s*- ", line):
            level = (len(line) - len(line.lstrip())) // 2
            p = doc.add_paragraph(style="List Bullet" if level == 0 else "List Bullet 2")
            add_runs(p, line.strip()[2:])
        elif re.match(r"^\d+\. ", line):
            p = doc.add_paragraph(style="List Number")
            add_runs(p, re.sub(r"^\d+\. ", "", line))
        elif line.startswith("> "):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.6)
            add_runs(p, line[2:]); [setattr(r, "italic", True) for r in p.runs]
        elif line.strip() in ("---", ""):
            pass
        else:
            add_runs(doc.add_paragraph(), line.strip())
        i += 1
    out.parent.mkdir(parents=True, exist_ok=True)
    doc.save(out)
    return out


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dist" / "Campus_OS_Documentation.docx"
    p = build(target)
    print(f"[build_docs] {p} ({p.stat().st_size / 1e6:.1f} MB)")

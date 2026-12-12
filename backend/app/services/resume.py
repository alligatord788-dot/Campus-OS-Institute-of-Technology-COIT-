"""Resume parsing, deterministic ATS score and AI rewrite suggestions (BLUEPRINT §10.5)."""
from __future__ import annotations

import io
import re

from fastapi import HTTPException

from ..llm.router import data_block, get_router
from ..llm.schemas import ResumeSuggestionsOut
from .skills import extract_skills, label, taxonomy

MAX_BYTES = 2 * 1024 * 1024
SECTIONS = {"education": ["education", "academic"], "experience": ["experience", "internship", "work"],
            "projects": ["project"], "skills": ["skill", "technical"], "achievements": ["achievement", "award", "honour", "honor"],
            "contact": ["@", "phone", "linkedin", "github"]}
ACTION_VERBS = {"built", "designed", "developed", "led", "implemented", "optimised", "optimized", "reduced", "improved",
                "analysed", "analyzed", "created", "automated", "simulated", "modelled", "modeled", "managed", "launched", "achieved"}
WEAK = ["responsible for", "worked on", "helped with", "involved in", "various", "etc"]


def extract_text(filename: str, data: bytes) -> str:
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "Files up to 2 MB are supported")
    name = filename.lower()
    try:
        if name.endswith(".pdf") or data[:4] == b"%PDF":
            from pypdf import PdfReader
            reader = PdfReader(io.BytesIO(data))
            text = "\n".join((p.extract_text() or "") for p in reader.pages[:6])
        elif name.endswith(".docx"):
            from docx import Document
            text = "\n".join(p.text for p in Document(io.BytesIO(data)).paragraphs)
        elif name.endswith((".txt", ".md")):
            text = data.decode("utf-8", errors="ignore")
        else:
            raise HTTPException(415, "Upload a PDF, DOCX or TXT resume")
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(422, "Could not read this file. Try exporting it again as PDF or DOCX.")
    text = re.sub(r"[ \t]+", " ", text).strip()
    if len(text) < 80:
        raise HTTPException(422, "Very little text was found. Scanned resumes are not supported; upload a text-based PDF.")
    return text[:20000]


def bullets(text: str) -> list[str]:
    out = []
    for line in text.splitlines():
        s = line.strip(" •-*–\t")
        if 25 <= len(s) <= 260:
            out.append(s)
    return out


def role_by_id(role_id: str | None) -> dict | None:
    for r in taxonomy()["roles"]:
        if r["id"] == role_id:
            return r
    return None


def analyse(text: str, target_role: str | None) -> dict:
    low = text.lower()
    present = {k: any(w in low for w in kws) for k, kws in SECTIONS.items()}
    skills = extract_skills(text)
    bl = bullets(text)
    quantified = [b for b in bl if re.search(r"\d", b)]
    verbs = [b for b in bl if b.split(" ")[0].lower().rstrip("ed") + "ed" in ACTION_VERBS or b.split(" ")[0].lower() in ACTION_VERBS]
    weak = [b for b in bl if any(w in b.lower() for w in WEAK)]
    role = role_by_id(target_role)
    kw_hit, kw_miss = [], []
    if role:
        for cs in role["core_skills"]:
            name = label(cs["skill"])
            words = [w for w in re.findall(r"[a-z+#]+", name.lower()) if len(w) > 2 and w not in {"and", "basics"}]
            (kw_hit if any(w in low for w in words) else kw_miss).append(name)
    words = len(text.split())
    # Deterministic, explainable score out of 100.
    parts = {
        "sections": round(25 * sum(present[k] for k in ("education", "experience", "projects", "skills", "contact")) / 5),
        "keywords": round(25 * (len(kw_hit) / max(1, len(kw_hit) + len(kw_miss))) if role else 25 * min(1, len(skills) / 10)),
        "impact": round(20 * min(1, len(quantified) / max(4, len(bl) * 0.5))) if bl else 0,
        "action_verbs": round(15 * min(1, len(verbs) / max(3, len(bl) * 0.4))) if bl else 0,
        "length": 15 if 250 <= words <= 900 else 9 if 150 <= words <= 1200 else 4,
    }
    if weak:
        parts["impact"] = max(0, parts["impact"] - min(6, 2 * len(weak)))
    return {"ats_score": int(sum(parts.values())), "breakdown": parts, "sections_present": present, "skills": skills,
            "keywords_found": kw_hit, "keywords_missing": kw_miss, "target_role": role["title"] if role else None,
            "stats": {"words": words, "bullets": len(bl), "quantified_bullets": len(quantified), "weak_phrases": len(weak)},
            "weak_bullets": weak[:5], "unquantified_bullets": [b for b in bl if b not in quantified][:5]}


def _fallback(a: dict) -> dict:
    rewrites = []
    for b in (a["weak_bullets"] + a["unquantified_bullets"])[:4]:
        core = re.sub(r"^(responsible for|worked on|helped with|involved in)\s+", "", b, flags=re.I)
        rewrites.append({"before": b, "after": f"Delivered {core[0].lower() + core[1:] if core else core}, improving [metric] by [X%] over [timeframe]",
                         "why": "Starts with a strong verb and leaves a slot for a measurable result."})
    tips = [f"Add '{k}' where you genuinely used it (a project, course or internship line)." for k in a["keywords_missing"][:5]]
    missing_sections = [k for k, v in a["sections_present"].items() if not v]
    if missing_sections:
        tips.append("Add a clear heading for: " + ", ".join(missing_sections) + ".")
    return {"rewrites": rewrites, "missing_keywords_tips": tips or ["Keyword coverage is good for this role."],
            "summary": f"ATS score {a['ats_score']}/100. Biggest lift: " +
                       ("add numbers to bullets." if a["breakdown"]["impact"] < 12 else "cover the missing role keywords.")}


def suggestions(text: str, a: dict) -> tuple[dict, dict]:
    res = get_router().generate(
        "resume_suggestions",
        "You are a resume coach for Indian engineering students. Rewrite weak bullets with strong verbs and a measurable "
        "result; use [X] placeholders instead of inventing numbers or facts. Suggest where missing keywords could honestly fit.",
        f"Target role: {a['target_role'] or 'general'}\nMissing keywords: {a['keywords_missing']}\n"
        f"Weak bullets: {a['weak_bullets']}\nUnquantified bullets: {a['unquantified_bullets']}\n" + data_block("resume", text[:4000]),
        ResumeSuggestionsOut, lambda: _fallback(a))
    return res.data.model_dump(), res.meta()


def build_resume_text(profile: dict, sections: dict) -> str:
    """Plain-text resume from the builder form, ATS-friendly (single column, standard headings)."""
    lines = [profile.get("name", ""), " | ".join(x for x in [profile.get("email"), profile.get("phone"), profile.get("link")] if x), ""]
    for head in ("Education", "Experience", "Projects", "Skills", "Achievements"):
        items = sections.get(head.lower()) or []
        if items:
            lines.append(head.upper())
            lines += [f"- {i}" for i in items]
            lines.append("")
    return "\n".join(lines).strip()

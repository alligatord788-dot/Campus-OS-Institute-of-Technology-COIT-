"""Deterministic AI-Fit / match % (BLUEPRINT §9)."""
from __future__ import annotations


def _norm(s: str) -> str:
    return s.strip().lower().replace("-", " ").replace("_", " ")


def match(student: dict, opp: dict) -> dict:
    """student: {skills: {skill: weight 0..1}, cgpa, department_code, batch_year}
    opp: {skills_required: [..], min_cgpa, eligible_departments: [codes], eligible_batches: [years]}"""
    req_raw = [s.strip() for s in opp.get("skills_required", []) if s.strip()]
    req = [_norm(s) for s in req_raw]
    have = {_norm(k): float(v) for k, v in student.get("skills", {}).items()}
    matched, missing = [], []
    got = 0.0
    for raw, r in zip(req_raw, req):
        w = have.get(r, 0.0)
        if w == 0.0:  # partial credit for token overlap, e.g. "python" in "python for data"
            toks = set(r.split())
            w = max((0.5 * v for k, v in have.items() if toks & set(k.split())), default=0.0)
        got += min(1.0, w)
        (matched if w >= 0.5 else missing).append(raw)
    skill_fit = got / len(req) if req else 0.5
    cgpa = float(student.get("cgpa") or 0.0)
    min_cgpa = float(opp.get("min_cgpa") or 0.0)
    academic_fit = max(0.0, min(1.0, (cgpa - min_cgpa) / 2.0 + 0.5))
    reasons = []
    deps = opp.get("eligible_departments") or []
    bats = opp.get("eligible_batches") or []
    if deps and student.get("department_code") not in deps:
        reasons.append("Open to " + ", ".join(deps) + " only")
    if bats and student.get("batch_year") not in bats:
        reasons.append("Open to batches " + ", ".join(str(b) for b in bats))
    if cgpa < min_cgpa:
        reasons.append(f"Needs CGPA {min_cgpa:g}+ (yours {cgpa:.2f})")
    eligible = not reasons
    pct = round(100 * (0.75 * skill_fit + 0.25 * academic_fit)) if eligible else 0
    return {"match_pct": pct, "eligible": eligible, "reasons": reasons, "matched_skills": matched,
            "missing_skills": missing, "skill_fit": round(skill_fit, 3), "academic_fit": round(academic_fit, 3)}

"""Shared skill vocabulary: role taxonomy (roles.json) plus campus core-engineering roles, and fuzzy matching."""
from __future__ import annotations

import json
import re
from functools import lru_cache

from ..config import settings

# Core-engineering roles that the public taxonomy does not cover (curated for Campus OS).
CORE_ROLES = [
    {"id": "process_engineer", "title": "Process Engineer", "family": "Core engineering",
     "summary": "Designs, runs and optimises chemical and process plants: mass and energy balances, unit operations and simulation.",
     "core_skills": [{"skill": "Process design", "weight": 3}, {"skill": "Mass transfer", "weight": 2}, {"skill": "Heat transfer", "weight": 2},
                     {"skill": "Thermodynamics", "weight": 2}, {"skill": "Aspen Plus", "weight": 2}, {"skill": "Reaction engineering", "weight": 2},
                     {"skill": "Process control", "weight": 1}],
     "nice_to_have": ["Python", "Excel", "Cost estimation"], "tools": ["Aspen Plus/HYSYS", "MATLAB", "Excel"],
     "entry_titles": ["Graduate Engineer Trainee (Process)", "Process Engineer"],
     "portfolio_signals": ["A plant-design or simulation project with a flowsheet", "Internship at a plant or EPC firm"]},
    {"id": "process_safety_engineer", "title": "Process Safety Engineer", "family": "Core engineering",
     "summary": "Identifies and controls process hazards using HAZOP, relief-system design and risk assessment.",
     "core_skills": [{"skill": "Process safety", "weight": 3}, {"skill": "HAZOP", "weight": 3}, {"skill": "Process design", "weight": 2},
                     {"skill": "Thermodynamics", "weight": 1}, {"skill": "Technical writing", "weight": 2}, {"skill": "Reaction engineering", "weight": 1}],
     "nice_to_have": ["Excel", "Communication", "Process control"], "tools": ["HAZOP worksheets", "PHA software", "Excel"],
     "entry_titles": ["Graduate Engineer Trainee (HSE)", "Process Safety Engineer"],
     "portfolio_signals": ["A HAZOP study of a lab or plant unit", "Safety course certificate"]},
    {"id": "cfd_analyst", "title": "CFD / Simulation Analyst", "family": "Core engineering",
     "summary": "Builds and validates computational fluid dynamics and heat-transfer simulations for equipment design.",
     "core_skills": [{"skill": "CFD", "weight": 3}, {"skill": "Fluid mechanics", "weight": 3}, {"skill": "Heat transfer", "weight": 2},
                     {"skill": "Numerical methods", "weight": 2}, {"skill": "Python", "weight": 1}, {"skill": "Transport phenomena", "weight": 2}],
     "nice_to_have": ["MATLAB", "CAD", "Technical writing"], "tools": ["OpenFOAM", "ANSYS Fluent", "ParaView"],
     "entry_titles": ["CFD Engineer", "Simulation Engineer"],
     "portfolio_signals": ["A validated pipe-flow or heat-exchanger simulation", "Mesh-independence study"]},
]

ALIASES = {
    "python": ["programming_python_java_cpp", "python"], "java": ["programming_python_java_cpp"], "c++": ["programming_python_java_cpp"],
    "programming": ["programming_python_java_cpp"], "c programming": ["programming_python_java_cpp"],
    "data structures": ["dsa"], "algorithms": ["dsa"], "sql": ["sql", "dbms_sql"], "dbms": ["dbms_sql"], "databases": ["dbms_sql"],
    "statistics": ["statistics"], "data analysis": ["data_analysis", "excel", "statistics"], "machine learning": ["machine_learning"],
    "react": ["react"], "git": ["git"], "docker": ["docker", "containers"], "excel": ["excel"], "operating systems": ["operating_systems"],
    "computer networks": ["computer_networks"], "matlab": ["matlab"], "embedded c": ["embedded_c"],
}


@lru_cache(maxsize=1)
def taxonomy() -> dict:
    data = json.loads((settings.reference_dir / "roles.json").read_text(encoding="utf-8"))
    roles = list(data["roles"]) + CORE_ROLES
    return {"skills": data["skills"], "roles": roles}


def label(skill: str) -> str:
    return taxonomy()["skills"].get(skill, skill)


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9+#]+", " ", s.lower()).strip()


def tokens(s: str) -> set[str]:
    stop = {"and", "of", "the", "basics", "with", "in", "for", "design"}
    return {t for t in norm(s).split() if t not in stop and len(t) > 1}


def has_skill(student_skills: dict[str, float], skill: str) -> float:
    """Return the student's strength (0..1) for a taxonomy id or free-text skill."""
    target_ids = {skill}
    lab = label(skill)
    best = 0.0
    for name, w in student_skills.items():
        n = norm(name)
        if n == norm(skill) or n == norm(lab) or skill in ALIASES.get(n, []):
            best = max(best, w)
            continue
        a, b = tokens(name), tokens(lab) | tokens(skill.replace("_", " "))
        if a and b and len(a & b) / len(a | b) >= 0.5:
            best = max(best, 0.6 * w)
    _ = target_ids
    return best


def extract_skills(text: str) -> list[str]:
    """Find vocabulary skills (taxonomy labels, campus course skills, common tools) mentioned in free text."""
    from ..seed.catalog import COURSES, EXTRA_SKILLS
    vocab: set[str] = set()
    for dept in COURSES.values():
        for sem in dept:
            for _, sk, _, _ in sem:
                vocab.update(sk)
    for v in EXTRA_SKILLS.values():
        vocab.update(v)
    for r in CORE_ROLES:
        vocab.update(x["skill"] for x in r["core_skills"])
    vocab.update(["Java", "C++", "JavaScript", "TypeScript", "Node.js", "Docker", "Kubernetes", "AWS", "Linux", "Machine learning",
                  "Deep learning", "TensorFlow", "PyTorch", "Pandas", "NumPy", "Power BI", "Tableau", "OpenFOAM", "ANSYS", "HYSYS",
                  "Leadership", "Teamwork", "Problem solving", "Data structures", "Algorithms", "REST APIs", "HTML", "CSS"])
    low = " " + norm(text) + " "
    found = [v for v in vocab if f" {norm(v)} " in low]
    return sorted(set(found), key=str.lower)

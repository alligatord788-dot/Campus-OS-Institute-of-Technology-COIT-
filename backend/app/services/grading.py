"""Relative grading engine (BLUEPRINT §8). Pure functions; mirrored in frontend/lib/grading.ts."""
from __future__ import annotations

from dataclasses import dataclass

DEFAULT_BANDS = [
    {"top_pct": 10, "grade_label": "A+", "grade_point": 10},
    {"top_pct": 15, "grade_label": "A", "grade_point": 9},
    {"top_pct": 25, "grade_label": "B", "grade_point": 8},
    {"top_pct": 25, "grade_label": "C", "grade_point": 7},
    {"top_pct": 15, "grade_label": "D", "grade_point": 6},
    {"top_pct": 10, "grade_label": "E", "grade_point": 5},
]
FAIL = {"grade_label": "F", "grade_point": 0}


@dataclass
class AssessmentSpec:
    id: int
    max_marks: float
    weight_pct: float


def weighted_total(specs: list[AssessmentSpec], scores: dict[int, tuple[float | None, bool]]) -> float | None:
    """scores: assessment_id -> (score or None, excused). Only conducted assessments are passed in.
    Absent (None, not excused) counts as 0; excused is dropped from this student's denominator."""
    num = den = 0.0
    for a in specs:
        score, excused = scores.get(a.id, (None, False))
        if excused:
            continue
        den += a.weight_pct
        num += (max(0.0, min(score or 0.0, a.max_marks)) / a.max_marks) * a.weight_pct
    return None if den == 0 else round(100.0 * num / den, 2)


def assign_grades(totals: dict[int, float], bands: list[dict] | None = None, abs_fail_pct: float = 35.0) -> dict[int, dict]:
    """Percentile-band grading with an absolute fail floor and a tie rule (equal totals -> same, higher grade)."""
    bands = bands or DEFAULT_BANDS
    out: dict[int, dict] = {}
    passing = sorted(((sid, t) for sid, t in totals.items() if t >= abs_fail_pct), key=lambda x: -x[1])
    for sid, t in totals.items():
        if t < abs_fail_pct:
            out[sid] = {**FAIL, "total_pct": t, "rank": None}
    n = len(passing)
    cum, acc = [], 0.0
    for b in bands:
        acc += float(b["top_pct"])
        cum.append(round(n * acc / 100.0))
    if cum:
        cum[-1] = max(cum[-1], n)  # last band absorbs the rest
    band_of_pos: list[int] = []
    for pos in range(n):
        bi = next((i for i, c in enumerate(cum) if pos < c), len(bands) - 1)
        band_of_pos.append(bi)
    first_pos_of_total: dict[float, int] = {}
    for pos, (sid, t) in enumerate(passing):
        first = first_pos_of_total.setdefault(t, pos)
        b = bands[band_of_pos[first]]
        out[sid] = {"grade_label": b["grade_label"], "grade_point": b["grade_point"], "total_pct": t, "rank": first + 1}
    return out


def distribution(grades: dict[int, dict]) -> dict[str, int]:
    d: dict[str, int] = {}
    for g in grades.values():
        d[g["grade_label"]] = d.get(g["grade_label"], 0) + 1
    return d


def validate_bands(bands: list[dict]) -> None:
    if not bands:
        raise ValueError("At least one band is required")
    total = sum(float(b["top_pct"]) for b in bands)
    if abs(total - 100.0) > 0.01:
        raise ValueError(f"Band shares must add up to 100% (now {total:g}%)")
    pts = [float(b["grade_point"]) for b in bands]
    if pts != sorted(pts, reverse=True):
        raise ValueError("Grade points must decrease from the top band down")

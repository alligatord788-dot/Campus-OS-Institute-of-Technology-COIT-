from __future__ import annotations

from app.services.grading import DEFAULT_BANDS, AssessmentSpec, assign_grades, validate_bands, weighted_total
from app.services.matching import match


def test_weighted_total_absent_and_excused():
    specs = [AssessmentSpec(1, 20, 20), AssessmentSpec(2, 50, 30)]
    assert weighted_total(specs, {1: (10, False), 2: (None, True)}) == 50.0  # excused dropped from denominator
    assert weighted_total(specs, {1: (10, False)}) == 20.0  # absent counts as zero


def test_grades_fail_floor_and_ties():
    totals = {1: 90, 2: 90, 3: 80, 4: 70, 5: 60, 6: 50, 7: 45, 8: 40, 9: 38, 10: 20}
    g = assign_grades(totals, DEFAULT_BANDS, 35)
    assert g[10]["grade_label"] == "F"
    assert g[1]["grade_label"] == g[2]["grade_label"] == "A+"


def test_validate_bands():
    validate_bands(DEFAULT_BANDS)
    bad = [dict(b) for b in DEFAULT_BANDS]
    bad[0]["top_pct"] = 50
    try:
        validate_bands(bad)
        raise AssertionError("should fail")
    except ValueError:
        pass


def test_match_gates_and_score():
    stu = {"skills": {"Python": 1.0, "Heat transfer": 0.8}, "cgpa": 7.0, "department_code": "CHE", "batch_year": 2024}
    ok = match(stu, {"skills_required": ["Python", "CFD"], "min_cgpa": 6.5, "eligible_departments": ["CHE"], "eligible_batches": [2024]})
    assert ok["eligible"] and 0 < ok["match_pct"] < 100
    low = match(stu, {"skills_required": ["Python"], "min_cgpa": 8.0, "eligible_departments": [], "eligible_batches": []})
    assert not low["eligible"]

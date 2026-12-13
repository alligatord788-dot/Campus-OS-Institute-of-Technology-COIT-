"""Admission assistant on official JoSAA / MCC closing ranks (BLUEPRINT §10.2). Guidance only."""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np
import pandas as pd

from ..config import settings

JOSAA_CATS = ["OPEN", "EWS", "OBC-NCL", "SC", "ST", "OPEN (PwD)", "EWS (PwD)", "OBC-NCL (PwD)", "SC (PwD)", "ST (PwD)"]
GENDERS = ["Gender-Neutral", "Female-only (including Supernumerary)"]
BRANCH_FOR_DEPT = {"CHE": "Chemical Engineering", "CSE": "Computer Science and Engineering",
                   "EE": "Electrical Engineering", "ME": "Mechanical Engineering"}


@lru_cache(maxsize=1)
def josaa() -> pd.DataFrame:
    df = pd.read_csv(settings.reference_dir / "josaa_closing_ranks.csv")
    df = df[(df["closing_rank_preparatory"] == False) & df["closing_rank"].notna()]  # noqa: E712
    return df


@lru_cache(maxsize=1)
def josaa_groups() -> pd.DataFrame:
    """One row per seat group with 2024-2026 closing ranks, a trend estimate and a spread-based scale."""
    df = josaa()
    key = ["institute", "institute_type", "branch", "program", "quota", "seat_type", "gender"]
    p = df.pivot_table(index=key, columns="year", values="closing_rank", aggfunc="first").reset_index()
    years = [y for y in (2024, 2025, 2026) if y in p.columns]
    vals = p[years].to_numpy(dtype=float)
    last = p[years[-1]].to_numpy(dtype=float)
    first = p[years[0]].to_numpy(dtype=float)
    nyears = np.sum(~np.isnan(vals), axis=1)
    trend = np.where(~np.isnan(first) & ~np.isnan(last), (last - first) / max(1, len(years) - 1), 0.0)
    est = np.where(np.isnan(last), np.nanmean(vals, axis=1), last + 0.5 * trend)
    spread = np.nanstd(vals, axis=1)
    p["closing_rank_est"] = np.round(est)
    p["scale"] = np.maximum(np.nan_to_num(spread, nan=0.0), 0.06 * est) + 25
    p["years_seen"] = nyears
    return p[p["closing_rank_est"].notna()]


def probability(rank: float, est: float, scale: float) -> float:
    z = max(-60.0, min(60.0, (est - rank) / scale))
    return 1 / (1 + math.exp(-z))


def bucket(p: float) -> str:
    return "Safe" if p >= 0.75 else "Target" if p >= 0.35 else "Reach"


def jee_options(rank: int, category: str, gender: str, home_state: str | None, branches: list[str] | None,
                institute_types: list[str] | None, exam: str = "main", limit: int = 30) -> dict:
    """exam='main' covers NIT/IIIT/GFTI (JEE Main CRL); exam='advanced' covers IITs (JEE Advanced rank)."""
    g = josaa_groups()
    q = g[g["institute_type"] == "IIT"] if exam == "advanced" else g[g["institute_type"] != "IIT"]
    q = q[q["seat_type"] == category]
    q = q[q["gender"].isin(["Gender-Neutral"] if gender == "Gender-Neutral" else GENDERS)]
    if institute_types:
        q = q[q["institute_type"].isin(institute_types)]
    if branches:
        pat = "|".join(b.lower() for b in branches)
        q = q[q["branch"].str.lower().str.contains(pat, regex=True)]
    # Home-state quota applies only at institutes in the candidate's state; approximated by matching the state in the name.
    if home_state:
        hs = q["quota"] == "HS"
        q = q[~hs | q["institute"].str.contains(home_state, case=False)]
    else:
        q = q[q["quota"] != "HS"]
    q = q.assign(p=[probability(rank, e, s) for e, s in zip(q["closing_rank_est"], q["scale"])])
    q = q[q["p"] >= 0.05]

    def row(r) -> dict:
        return {"institute": r["institute"], "institute_type": r["institute_type"], "branch": r["branch"], "program": r["program"],
                "quota": r["quota"], "gender": r["gender"],
                "closing": {str(y): (None if pd.isna(r.get(y)) else int(r[y])) for y in (2024, 2025, 2026) if y in r},
                "closing_rank_est": int(r["closing_rank_est"]), "probability": round(float(r["p"]), 3), "bucket": bucket(float(r["p"]))}

    reach = q[q["p"] < 0.35].sort_values("p", ascending=False)
    target = q[(q["p"] >= 0.35) & (q["p"] < 0.75)].sort_values("p", ascending=False)
    safe = q[q["p"] >= 0.75].sort_values("closing_rank_est")  # the most competitive seats you still clear comfortably
    picked = [row(r) for _, r in reach.head(8).iterrows()] + [row(r) for _, r in target.head(12).iterrows()] + \
             [row(r) for _, r in safe.head(10).iterrows()]
    return {"rank": rank, "exam": exam, "category": category, "gender": gender,
            "counts": {"Safe": len(safe), "Target": len(target), "Reach": len(reach)}, "options": picked[:limit],
            "disclaimer": "Guidance from 2024–2026 JoSAA final-round closing ranks. Not a prediction or guarantee of allotment."}


def peer_institutes() -> list[str]:
    g = josaa_groups()
    return sorted(g[g["institute_type"] == "NIT"]["institute"].unique().tolist())


def batch_analytics(applicants: list[dict], peer: str) -> dict:
    """Use a peer institute's closing ranks as expected cut-offs for our four branches."""
    g = josaa_groups()
    peer_rows = g[(g["institute"] == peer) & (g["gender"] == "Gender-Neutral") & (g["quota"].isin(["OS", "AI"]))]
    out = {}
    for dept, branch_name in BRANCH_FOR_DEPT.items():
        rows = peer_rows[peer_rows["branch"].str.startswith(branch_name)]
        cutoffs = {r["seat_type"]: int(r["closing_rank_est"]) for _, r in rows.iterrows()}
        scales = {r["seat_type"]: float(r["scale"]) for _, r in rows.iterrows()}
        interested = [a for a in applicants if dept in a["preferences"]]
        likely = 0.0  # expected number of interested applicants who would clear the peer cut-off
        by_cat: dict[str, int] = {}
        for a in interested:
            cat = a["category"]
            by_cat[cat] = by_cat.get(cat, 0) + 1
            if cat in cutoffs:
                likely += probability(a["rank"], cutoffs[cat], scales[cat])
        out[dept] = {"branch": branch_name, "expected_cutoffs": cutoffs, "interested": len(interested),
                     "expected_admits": round(likely, 1), "category_mix": by_cat}
    return {"peer_institute": peer, "branches": out,
            "note": "Expected cut-offs use the peer institute's JoSAA closing ranks (other-state quota, gender-neutral)."}


@lru_cache(maxsize=1)
def mcc() -> pd.DataFrame:
    return pd.read_csv(settings.reference_dir / "mcc_closing_ranks.csv")


def neet_options(rank: int, category: str, course: str = "MBBS", limit: int = 30) -> dict:
    df = mcc()
    q = df[(df["course"] == course) & (df["category"] == category) & (df["quota"].isin(["All India", "Open Seat Quota"]))]
    latest = q.sort_values(["year", "round"]).groupby(["institute_name", "quota"]).tail(1)
    hist = q.groupby(["institute_name", "quota"])["closing_rank"].agg(["min", "max"]).reset_index()
    latest = latest.merge(hist, on=["institute_name", "quota"])
    rows = []
    for _, r in latest.iterrows():
        est = float(r["closing_rank"])
        scale = max(float(r["max"] - r["min"]) / 2, 0.08 * est) + 25
        p = probability(rank, est, scale)
        if p >= 0.05:
            rows.append({"institute": r["institute_name"], "quota": r["quota"], "course": course, "year": int(r["year"]),
                         "round": int(r["round"]), "closing_rank": int(est), "probability": round(p, 3), "bucket": bucket(p)})
    rows.sort(key=lambda x: (-x["probability"], x["closing_rank"]))
    groups = {b: [x for x in rows if x["bucket"] == b] for b in ("Safe", "Target", "Reach")}
    picked = groups["Reach"][:8] + groups["Target"][:12] + groups["Safe"][:10]
    return {"rank": rank, "category": category, "counts": {b: len(v) for b, v in groups.items()},
            "options": sorted(picked, key=lambda x: -x["probability"])[:limit],
            "disclaimer": "Guidance from MCC 2024–2025 Round 1 and Round 3 allotments; see data/reference/SOURCES.md for limitations."}


# ---------------------------------------------------------------- this institute's own B.Tech admission (JEE Advanced)
CAMPUS_PROGRAMS = [("CHE", "Chemical Engineering"), ("CSE", "Computer Science and Engineering"),
                   ("EE", "Electrical Engineering"), ("ME", "Mechanical Engineering")]
CAMPUS_SEATS = {"CHE": 92, "CSE": 128, "EE": 110, "ME": 120}


@lru_cache(maxsize=1)
def campus_cutoffs() -> pd.DataFrame:
    """Closing ranks for this institute, modelled as the median of the same branch across IITs (final JoSAA round).

    An institute that deploys Campus OS replaces this with its own JoSAA history (same columns)."""
    df = josaa()
    df = df[(df["institute_type"] == "IIT") & (df["quota"] == "AI") & df["program_detail"].str.contains("4 Years, Bachelor of Technology")]
    rows = []
    for code, branch in CAMPUS_PROGRAMS:
        sub = df[df["branch"] == branch]
        for (year, cat, gender), g in sub.groupby(["year", "seat_type", "gender"]):
            rows.append({"code": code, "branch": branch, "year": int(year), "category": cat, "gender": gender,
                         "opening": int(g["opening_rank"].median()), "closing": int(g["closing_rank"].median())})
    return pd.DataFrame(rows)


def campus_predict(rank: int, category: str, gender: str) -> dict:
    cut = campus_cutoffs()
    pools = ["Gender-Neutral"] if gender == "Gender-Neutral" else GENDERS
    out = []
    for code, branch in CAMPUS_PROGRAMS:
        best = None
        for pool in pools:
            h = cut[(cut["code"] == code) & (cut["category"] == category) & (cut["gender"] == pool)].sort_values("year")
            if h.empty:
                continue
            closes = h["closing"].to_numpy(dtype=float)
            trend = (closes[-1] - closes[0]) / max(1, len(closes) - 1)
            est = closes[-1] + 0.5 * trend
            scale = max(float(np.std(closes)), 0.06 * est) + 25
            p = probability(rank, est, scale)
            item = {"code": code, "branch": branch, "pool": pool, "seats": CAMPUS_SEATS[code],
                    "history": [{"year": int(r.year), "opening": int(r.opening), "closing": int(r.closing)} for r in h.itertuples()],
                    "expected_closing": int(round(est)), "probability": round(p, 3), "bucket": bucket(p)}
            if best is None or item["probability"] > best["probability"]:
                best = item
        if best:
            out.append(best)
    out.sort(key=lambda x: -x["probability"])
    return {"rank": rank, "category": category, "gender": gender, "programs": out,
            "note": ("Chances use this institute's closing ranks from the last three JoSAA final rounds (category rank, all-India quota). "
                     "They are guidance, not a guarantee of allotment.")}

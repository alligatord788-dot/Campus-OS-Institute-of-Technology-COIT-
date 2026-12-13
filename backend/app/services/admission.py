"""B.Tech admission guidance for this institute, from its JoSAA closing ranks. Guidance only, never a promise of a seat."""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np
import pandas as pd

from ..config import settings

JOSAA_CATS = ["OPEN", "EWS", "OBC-NCL", "SC", "ST", "OPEN (PwD)", "EWS (PwD)", "OBC-NCL (PwD)", "SC (PwD)", "ST (PwD)"]
GENDERS = ["Gender-Neutral", "Female-only (including Supernumerary)"]


@lru_cache(maxsize=1)
def josaa() -> pd.DataFrame:
    df = pd.read_csv(settings.reference_dir / "josaa_closing_ranks.csv")
    df = df[(df["closing_rank_preparatory"] == False) & df["closing_rank"].notna()]  # noqa: E712
    return df


def probability(rank: float, est: float, scale: float) -> float:
    z = max(-60.0, min(60.0, (est - rank) / scale))
    return 1 / (1 + math.exp(-z))


def bucket(p: float) -> str:
    return "Safe" if p >= 0.75 else "Target" if p >= 0.35 else "Reach"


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


def campus_batch(applicants: list[dict]) -> dict:
    """Expected outlook for this cycle's applicants against this institute's own expected closing ranks."""
    cut = campus_cutoffs()
    out = {}
    for code, branch in CAMPUS_PROGRAMS:
        rows = cut[(cut["code"] == code) & (cut["gender"] == "Gender-Neutral")]
        est, scale = {}, {}
        for cat, g in rows.groupby("category"):
            closes = g.sort_values("year")["closing"].to_numpy(dtype=float)
            trend = (closes[-1] - closes[0]) / max(1, len(closes) - 1)
            est[cat] = int(round(closes[-1] + 0.5 * trend))
            scale[cat] = max(float(np.std(closes)), 0.06 * est[cat]) + 25
        interested = [a for a in applicants if code in a["preferences"]]
        likely = sum(probability(a["rank"], est[a["category"]], scale[a["category"]]) for a in interested if a["category"] in est)
        out[code] = {"branch": branch, "seats": CAMPUS_SEATS[code], "expected_cutoffs": est, "interested": len(interested),
                     "expected_admits": round(likely, 1)}
    return {"branches": out, "note": "Expected closing ranks come from this institute's last three JoSAA final rounds (gender-neutral pool)."}

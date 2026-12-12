"""Performance-prediction ML pipeline with governance (BLUEPRINT §10.1).

- Training data: synthetic institutional history (final_grades with summary features).
- Two models: early-warning (no internal marks) and full (with internal marks to date).
- Frozen evaluation set (hash recorded), 5-fold CV for selection on the development split only.
- Champion/challenger on the same frozen set; rollback; PSI + mean-shift drift.
- Explanations: baseline-substitution attribution (model-agnostic, deterministic).
"""
from __future__ import annotations

import hashlib
import json
import pickle
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import GridSearchCV, KFold, cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeRegressor
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from ..config import settings
from ..models import DriftReport, FinalGrade, ModelVersion

FEATURES = {
    "early": ["attendance_pct", "early_pct", "prep_level", "prior_cgpa"],
    "full": ["attendance_pct", "early_pct", "internal_pct", "prep_level", "prior_cgpa"],
}
LABELS = {"attendance_pct": "Attendance", "early_pct": "Early assessments", "internal_pct": "Internal marks so far",
          "prep_level": "Self-rated preparation", "prior_cgpa": "Prior CGPA"}
UNITS = {"attendance_pct": "%", "early_pct": "%", "internal_pct": "%", "prep_level": "/5", "prior_cgpa": ""}


def band(pct: float) -> str:
    return "at_risk" if pct < 40 else "watch" if pct < 55 else "on_track"


def _candidates() -> dict[str, Pipeline]:
    def pipe(model):
        return Pipeline([("impute", SimpleImputer(strategy="median")), ("scale", StandardScaler()), ("model", model)])
    return {
        "ridge": pipe(Ridge(alpha=1.0)),
        "decision_tree": pipe(DecisionTreeRegressor(max_depth=5, min_samples_leaf=10, random_state=0)),
        "random_forest": pipe(RandomForestRegressor(n_estimators=150, min_samples_leaf=5, random_state=0, n_jobs=1)),
        "hist_gradient_boosting": pipe(HistGradientBoostingRegressor(max_iter=200, learning_rate=0.06, random_state=0)),
    }


GRIDS = {
    "random_forest": {"model__n_estimators": [100, 200], "model__min_samples_leaf": [3, 8]},
    "hist_gradient_boosting": {"model__learning_rate": [0.04, 0.08], "model__max_depth": [None, 4]},
    "decision_tree": {"model__max_depth": [4, 6, 8]},
    "ridge": {"model__alpha": [0.3, 1.0, 3.0]},
}


def history_frame(db: Session) -> pd.DataFrame:
    rows = db.execute(select(FinalGrade.id, FinalGrade.attendance_pct, FinalGrade.early_pct, FinalGrade.internal_pct,
                             FinalGrade.prep_level, FinalGrade.prior_cgpa, FinalGrade.total_pct)
                      .where(FinalGrade.early_pct.is_not(None))).all()
    return pd.DataFrame(rows, columns=["id", *FEATURES["full"], "total_pct"]).astype(float)


def _hash(df: pd.DataFrame) -> str:
    return hashlib.sha256(pd.util.hash_pandas_object(df, index=False).values.tobytes()).hexdigest()[:16]


def _eval_split(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, str]:
    """Frozen evaluation set: created once, stored by row id, never used for selection or tuning."""
    path = settings.registry_dir / "eval_set.json"
    if path.exists():
        ids = set(json.loads(path.read_text())["ids"])
    else:
        rng = np.random.default_rng(7)
        bands = df["total_pct"].map(band)
        ids = set()
        for b in sorted(bands.unique()):
            idx = df.index[bands == b].to_numpy()
            k = max(1, int(round(0.2 * len(idx))))
            ids |= set(df.loc[rng.choice(idx, size=k, replace=False), "id"].astype(int).tolist())
        path.write_text(json.dumps({"ids": sorted(ids), "created_at": datetime.now().isoformat(timespec="seconds")}))
    mask = df["id"].astype(int).isin(ids)
    ev, dev = df[mask], df[~mask]
    return dev, ev, _hash(ev)


def _metrics(y_true, y_pred) -> dict:
    tb = [band(v) for v in y_true]
    pb = [band(v) for v in y_pred]
    labels = ["at_risk", "watch", "on_track"]
    conf = [[sum(1 for a, b in zip(tb, pb) if a == t and b == p) for p in labels] for t in labels]
    risk_true = sum(1 for t in tb if t != "on_track")
    risk_hit = sum(1 for t, p in zip(tb, pb) if t != "on_track" and p != "on_track")
    return {"mae": round(float(mean_absolute_error(y_true, y_pred)), 3), "r2": round(float(r2_score(y_true, y_pred)), 4),
            "band_accuracy": round(sum(a == b for a, b in zip(tb, pb)) / len(tb), 4),
            "risk_recall": round(risk_hit / risk_true, 4) if risk_true else None,
            "confusion": {"labels": labels, "matrix": conf}, "n_eval": len(tb)}


def _model_path(version: str):
    return settings.registry_dir / f"{version}.pkl"


def train(db: Session, kind: str) -> dict:
    df = history_frame(db)
    dev, ev, ev_hash = _eval_split(df)
    feats = FEATURES[kind]
    X, y = dev[feats], dev["total_pct"]
    cv = KFold(n_splits=5, shuffle=True, random_state=0)
    cv_table = {}
    for name, pipe in _candidates().items():
        scores = -cross_val_score(pipe, X, y, cv=cv, scoring="neg_mean_absolute_error")
        cv_table[name] = {"cv_mae_mean": round(float(scores.mean()), 3), "cv_mae_std": round(float(scores.std()), 3)}
    best = min(cv_table, key=lambda n: cv_table[n]["cv_mae_mean"])
    gs = GridSearchCV(_candidates()[best], GRIDS[best], cv=cv, scoring="neg_mean_absolute_error").fit(X, y)
    model = gs.best_estimator_
    metrics = _metrics(ev["total_pct"].to_numpy(), model.predict(ev[feats]))
    metrics.update({"cv": cv_table, "selected": best, "best_params": {k: (v if v is None or isinstance(v, (int, float, str)) else str(v)) for k, v in gs.best_params_.items()},
                    "n_train": len(dev), "features": feats})
    baseline = {f: {"mean": float(dev[f].mean()), "std": float(dev[f].std()),
                    "edges": [float(x) for x in np.unique(np.nanquantile(dev[f], np.linspace(0, 1, 11)))]} for f in feats}
    version = f"{kind}-{datetime.now():%Y%m%d-%H%M%S}"
    with open(_model_path(version), "wb") as fh:
        pickle.dump({"model": model, "features": feats, "baseline": baseline, "kind": kind}, fh)
    champion = db.scalar(select(ModelVersion).where(ModelVersion.kind == kind, ModelVersion.is_champion))
    promote = True
    champ_mae = None
    if champion is not None:
        champ = load(champion.version)
        champ_mae = round(float(mean_absolute_error(ev["total_pct"], champ["model"].predict(ev[champ["features"]]))), 3)
        promote = metrics["mae"] <= champ_mae
    metrics["champion_mae_on_same_eval"] = champ_mae
    mv = ModelVersion(version=version, kind=kind, algorithm=best, metrics_json=metrics, data_hash=_hash(dev),
                      eval_set_hash=ev_hash, is_champion=False)
    db.add(mv)
    if promote:
        db.execute(update(ModelVersion).where(ModelVersion.kind == kind).values(is_champion=False))
        mv.is_champion = True
    db.commit()
    _CACHE.clear()
    return {"version": version, "promoted": promote, "metrics": metrics}


def rollback(db: Session, version: str) -> None:
    mv = db.scalar(select(ModelVersion).where(ModelVersion.version == version))
    if mv is None or mv.kind == "benchmark" or not _model_path(version).exists():
        raise ValueError("Unknown model version")
    db.execute(update(ModelVersion).where(ModelVersion.kind == mv.kind).values(is_champion=False))
    mv.is_champion = True
    db.commit()
    _CACHE.clear()


_CACHE: dict[str, dict] = {}


def load(version: str) -> dict:
    if version not in _CACHE:
        with open(_model_path(version), "rb") as fh:
            _CACHE[version] = pickle.load(fh)
    return _CACHE[version]


def champion(db: Session, kind: str) -> tuple[str, dict] | None:
    mv = db.scalar(select(ModelVersion).where(ModelVersion.kind == kind, ModelVersion.is_champion))
    if mv is None or not _model_path(mv.version).exists():
        return None
    return mv.version, load(mv.version)


@dataclass
class Forecast:
    predicted_pct: float
    band: str
    model_version: str
    kind: str
    factors: list[dict]


def _kind_for(features: dict) -> str:
    return "full" if features.get("internal_pct") is not None and features.get("_coverage", 1.0) >= 0.5 else "early"


def predict_many(db: Session, rows_in: list[dict], cohort_means: dict | None = None) -> list[Forecast | None]:
    """Batch version of predict_one: one model call per model kind for all students and their what-if rows."""
    out: list[Forecast | None] = [None] * len(rows_in)
    by_kind: dict[str, list[int]] = defaultdict(list)
    for i, f in enumerate(rows_in):
        by_kind[_kind_for(f)].append(i)
    for kind, idxs in by_kind.items():
        ch = champion(db, kind) or champion(db, "early")
        if ch is None:
            continue
        version, art = ch
        feats = art["features"]
        ref = cohort_means or {f: art["baseline"][f]["mean"] for f in feats}
        matrix, spans = [], []
        for i in idxs:
            base_row = [rows_in[i].get(f) for f in feats]
            present = [f for f in feats if rows_in[i].get(f) is not None]
            start = len(matrix)
            matrix.append(base_row)
            # One what-if row per present feature, swapped to the reference (class) value.
            matrix += [[ref.get(g, art["baseline"][g]["mean"]) if g == f else v for g, v in zip(feats, base_row)] for f in present]
            spans.append((i, start, present))
        preds = art["model"].predict(pd.DataFrame(matrix, columns=feats, dtype=float))
        for i, start, present in spans:
            pred = float(np.clip(preds[start], 0, 100))
            factors = []
            for j, f in enumerate(present, start=1):
                factors.append({"feature": f, "label": LABELS[f], "value": round(float(rows_in[i][f]), 1), "unit": UNITS[f],
                                "reference": round(float(ref.get(f, art["baseline"][f]["mean"])), 1),
                                "impact": round(pred - float(preds[start + j]), 1)})
            factors.sort(key=lambda d: -abs(d["impact"]))
            out[i] = Forecast(round(pred, 1), band(pred), version, art["kind"], factors[:3])
    return out


def predict_one(db: Session, features: dict, cohort_means: dict | None = None) -> Forecast | None:
    """features: dict with FEATURES['full'] keys (internal_pct may be None -> early model)."""
    return predict_many(db, [features], cohort_means)[0]


def psi(expected: np.ndarray, actual: np.ndarray, edges: list[float]) -> float:
    if len(edges) < 3 or len(actual) == 0:
        return 0.0
    e = np.histogram(expected, bins=edges)[0] / max(1, len(expected))
    a = np.histogram(np.clip(actual, edges[0], edges[-1]), bins=edges)[0] / max(1, len(actual))
    e = np.clip(e, 1e-4, None)
    a = np.clip(a, 1e-4, None)
    return float(np.sum((a - e) * np.log(a / e)))


def drift(db: Session, current: pd.DataFrame) -> dict:
    ch = champion(db, "full") or champion(db, "early")
    if ch is None:
        return {"features": [], "any_drift": False}
    version, art = ch
    hist = history_frame(db)
    rows = []
    for f in art["features"]:
        if f not in current or current[f].dropna().empty:
            continue
        cur = current[f].dropna().to_numpy(dtype=float)
        base = art["baseline"][f]
        p = psi(hist[f].dropna().to_numpy(), cur, base["edges"])
        shift = (cur.mean() - base["mean"]) / base["mean"] * 100 if base["mean"] else 0.0
        rows.append({"feature": f, "label": LABELS[f], "baseline_mean": round(base["mean"], 2), "current_mean": round(float(cur.mean()), 2),
                     "mean_shift_pct": round(float(shift), 1), "psi": round(p, 3),
                     "flag": bool(p > 0.2 or abs(shift) > 15)})
    any_d = any(r["flag"] for r in rows)
    db.add(DriftReport(model_version=version, features_json=rows, any_drift=any_d))
    db.commit()
    return {"model_version": version, "features": rows, "any_drift": any_d}


def benchmark(db: Session) -> dict:
    """External validity check on UCI Student Performance (Portuguese course): same pipeline, real data."""
    path = settings.benchmark_dir / "uci_student_por.csv"
    if not path.exists():
        return {}
    df = pd.read_csv(path, sep=";")
    df["G3_pct"] = df["G3"] * 5.0
    variants = {"benchmark_full": ["G1", "G2", "absences", "studytime", "failures"],
                "benchmark_early": ["absences", "studytime", "failures", "Medu", "higher_yes"]}
    df["higher_yes"] = (df["higher"] == "yes").astype(int)
    out = {}
    rng = np.random.default_rng(11)
    test = rng.random(len(df)) < 0.2
    for name, feats in variants.items():
        X, y = df[feats].astype(float), df["G3_pct"]
        pipe = _candidates()["random_forest"].fit(X[~test], y[~test])
        m = _metrics(y[test].to_numpy(), pipe.predict(X[test]))
        m.update({"features": feats, "dataset": "UCI Student Performance (Portuguese), Cortez & Silva 2008", "n_train": int((~test).sum())})
        out[name] = m
        version = f"{name}-uci"
        if db.scalar(select(ModelVersion.id).where(ModelVersion.version == version)) is None:
            db.add(ModelVersion(version=version, kind="benchmark", algorithm="random_forest", metrics_json=m,
                                data_hash=_hash(df[feats]), eval_set_hash="uci-holdout-20pct", is_champion=False))
    db.commit()
    return out


def bootstrap(db: Session) -> None:
    """Train both models and the benchmark if nothing is registered yet (first boot)."""
    for kind in ("early", "full"):
        if champion(db, kind) is None:
            train(db, kind)
    if db.scalar(select(ModelVersion.id).where(ModelVersion.kind == "benchmark")) is None:
        benchmark(db)

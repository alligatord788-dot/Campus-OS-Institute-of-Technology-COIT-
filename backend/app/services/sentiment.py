"""Local, deterministic sentiment scoring (VADER). No external calls."""
from __future__ import annotations

from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

_an = SentimentIntensityAnalyzer()


def score_text(text: str) -> tuple[str, float]:
    if not text or not text.strip():
        return "neutral", 0.0
    c = _an.polarity_scores(text)["compound"]
    label = "positive" if c >= 0.25 else "negative" if c <= -0.15 else "mixed"
    return label, round(c, 3)

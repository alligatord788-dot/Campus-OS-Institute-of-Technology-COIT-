"""Speech to text for spoken interview answers, through Groq's Whisper endpoint (OpenAI-compatible).

Browser speech recognition is unreliable outside Chrome and often fails on restricted networks, so the
browser records audio and the server transcribes it. Without a Groq key the page falls back to typing."""
from __future__ import annotations

import logging
import os

import httpx
from fastapi import HTTPException

from ..llm.router import get_router

log = logging.getLogger("campus_os")
URL = "https://api.groq.com/openai/v1/audio/transcriptions"
MAX_BYTES = 10 * 1024 * 1024


def available() -> bool:
    p = get_router().providers.get("groq")
    return bool(p and p.keys and any(not k.disabled for k in p.keys))


def transcribe(data: bytes, filename: str, content_type: str) -> str:
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "Recordings up to 10 MB (about 5 minutes) are supported")
    if len(data) < 1000:
        raise HTTPException(422, "The recording is empty. Check that your microphone is on and try again.")
    p = get_router().providers.get("groq")
    if not p or not p.keys:
        raise HTTPException(503, "Voice answers need the speech service, which isn't set up here. Please type your answer.")
    model = os.getenv("GROQ_STT_MODEL", "whisper-large-v3-turbo")
    for _ in range(len(p.keys)):
        ks = p.next_key()
        if ks is None:
            break
        try:
            r = httpx.post(URL, headers={"Authorization": f"Bearer {ks.key}"},
                           files={"file": (filename or "answer.webm", data, content_type or "audio/webm")},
                           data={"model": model, "language": "en", "temperature": "0", "response_format": "json"}, timeout=40)
        except Exception as e:  # network error
            log.warning("[Voice] groq %s", type(e).__name__)
            continue
        if r.status_code in (401, 403):
            ks.disabled = True
            log.warning("[Voice] groq %s", r.status_code)
            continue
        if r.status_code >= 400:
            log.warning("[Voice] groq %s", r.status_code)
            continue
        return (r.json().get("text") or "").strip()
    raise HTTPException(503, "The speech service is busy. Please try again in a minute, or type your answer.")

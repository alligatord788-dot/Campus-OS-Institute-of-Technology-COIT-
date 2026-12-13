"""LLM provider adapters. Each returns raw text (expected to be JSON) or raises ProviderError.

Keys come only from the environment. Nothing here logs keys, headers or prompt contents.
"""
from __future__ import annotations

import os
import time
from dataclasses import dataclass, field

import httpx


class ProviderError(Exception):
    def __init__(self, status: int | str, retryable: bool = True, auth: bool = False):
        super().__init__(str(status))
        self.status = status
        self.retryable = retryable
        self.auth = auth


def _keys(env: str) -> list[str]:
    return [k.strip() for k in os.getenv(env, "").split(",") if k.strip()]


# Defaults checked against each provider's public model list on 13 Dec 2026; override in backend/.env.
DEFAULT_MODELS = {
    "GEMINI_MODELS": "gemini-3.6-flash,gemini-3.5-flash-lite",
    "GROQ_MODELS": "openai/gpt-oss-120b",
    "NVIDIA_MODELS": "nvidia/nemotron-3.5-lightning-30b-a3b",
    "OPENROUTER_MODELS": "google/gemma-4-31b-it:free,nvidia/nemotron-3.5-lightning:free",
    "ANTHROPIC_MODELS": "claude-haiku-5-5",
    "OLLAMA_MODELS": "",
}


def _models(env: str) -> list[str]:
    raw = os.getenv(env, "").strip() or DEFAULT_MODELS.get(env, "")
    return [m.strip() for m in raw.split(",") if m.strip()]


@dataclass
class KeyState:
    key: str
    cooldown_until: float = 0.0
    disabled: bool = False


@dataclass
class Provider:
    name: str
    models: list[str]
    keys: list[KeyState] = field(default_factory=list)
    needs_key: bool = True
    _rr: int = 0

    def configured(self) -> bool:
        return bool(self.models) and (bool(self.keys) or not self.needs_key)

    def next_key(self) -> KeyState | None:
        if not self.needs_key:
            return KeyState("")
        now = time.time()
        n = len(self.keys)
        for i in range(n):
            ks = self.keys[(self._rr + i) % n]
            if not ks.disabled and ks.cooldown_until <= now:
                self._rr = (self._rr + i + 1) % n
                return ks
        return None

    def cooldown_left(self) -> float:
        if not self.needs_key or not self.keys:
            return 0.0
        live = [k for k in self.keys if not k.disabled]
        if not live:
            return -1.0
        return max(0.0, min(k.cooldown_until for k in live) - time.time())

    # ---- override
    def call(self, model: str, key: str, system: str, user: str, timeout: float, temperature: float) -> str:  # pragma: no cover
        raise NotImplementedError


def _raise_for(r: httpx.Response) -> None:
    if r.status_code == 400 and "API_KEY_INVALID" in r.text:  # Gemini reports a bad key as 400
        raise ProviderError(401, retryable=False, auth=True)
    if r.status_code in (401, 403):
        raise ProviderError(r.status_code, retryable=False, auth=True)
    if r.status_code == 429 or r.status_code >= 500:
        raise ProviderError(r.status_code, retryable=True)
    if r.status_code >= 400:
        raise ProviderError(r.status_code, retryable=True)


class Gemini(Provider):
    def call(self, model, key, system, user, timeout, temperature):
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        body = {"system_instruction": {"parts": [{"text": system}]},
                "contents": [{"role": "user", "parts": [{"text": user}]}],
                "generationConfig": {"responseMimeType": "application/json", "temperature": temperature}}
        # Gemini 3 models think at a high level by default, which can take 10 s+. Short JSON answers don't need it.
        level = os.getenv("GEMINI_THINKING_LEVEL", "low").strip()
        if level and model.startswith("gemini-3"):
            body["generationConfig"]["thinkingConfig"] = {"thinkingLevel": level}
        r = httpx.post(url, json=body, headers={"x-goog-api-key": key}, timeout=timeout)
        if r.status_code == 400 and "thinking" in r.text.lower() and "thinkingConfig" in body["generationConfig"]:
            body["generationConfig"].pop("thinkingConfig")  # model doesn't accept that level: use its default
            r = httpx.post(url, json=body, headers={"x-goog-api-key": key}, timeout=timeout)
        _raise_for(r)
        data = r.json()
        try:
            return "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"])
        except (KeyError, IndexError):
            raise ProviderError("empty")


    def grounded(self, model, key, system, user, timeout):
        """Plain-text answer with Grounding with Google Search. Returns (text, sources, search_entry_html)."""
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        body = {"system_instruction": {"parts": [{"text": system}]},
                "contents": [{"role": "user", "parts": [{"text": user}]}],
                "tools": [{"google_search": {}}], "generationConfig": {"temperature": 0.3}}
        level = os.getenv("GEMINI_THINKING_LEVEL", "low").strip()
        if level and model.startswith("gemini-3"):
            body["generationConfig"]["thinkingConfig"] = {"thinkingLevel": level}
        r = httpx.post(url, json=body, headers={"x-goog-api-key": key}, timeout=timeout)
        if r.status_code == 400 and "thinking" in r.text.lower():
            body["generationConfig"].pop("thinkingConfig", None)
            r = httpx.post(url, json=body, headers={"x-goog-api-key": key}, timeout=timeout)
        _raise_for(r)
        cand = (r.json().get("candidates") or [{}])[0]
        text = "".join(p.get("text", "") for p in (cand.get("content") or {}).get("parts", []))
        if not text.strip():
            raise ProviderError("empty")
        gm = cand.get("groundingMetadata") or {}
        sources, seen = [], set()
        for ch in gm.get("groundingChunks") or []:
            w = ch.get("web") or {}
            if w.get("uri") and w["uri"] not in seen:
                seen.add(w["uri"])
                sources.append({"title": w.get("title") or w["uri"], "url": w["uri"]})
        entry = ((gm.get("searchEntryPoint") or {}).get("renderedContent")) or ""
        return text, sources[:6], entry


class OpenAICompatible(Provider):
    base_url: str = ""

    def call(self, model, key, system, user, timeout, temperature):
        body = {"model": model, "temperature": temperature, "response_format": {"type": "json_object"},
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
        r = httpx.post(self.base_url.rstrip("/") + "/chat/completions", json=body,
                       headers={"Authorization": f"Bearer {key}"}, timeout=timeout)
        _raise_for(r)
        try:
            return r.json()["choices"][0]["message"]["content"] or ""
        except (KeyError, IndexError, TypeError):
            raise ProviderError("empty")


class Anthropic(Provider):
    def call(self, model, key, system, user, timeout, temperature):
        body = {"model": model, "max_tokens": 1500, "temperature": temperature, "system": system,
                "messages": [{"role": "user", "content": user + "\n\nRespond with a single JSON object only."}]}
        r = httpx.post("https://api.anthropic.com/v1/messages", json=body, timeout=timeout,
                       headers={"x-api-key": key, "anthropic-version": "2023-06-01"})
        _raise_for(r)
        try:
            return "".join(b.get("text", "") for b in r.json()["content"] if b.get("type") == "text")
        except (KeyError, TypeError):
            raise ProviderError("empty")


class Ollama(Provider):
    base_url: str = "http://localhost:11434"

    def call(self, model, key, system, user, timeout, temperature):
        body = {"model": model, "stream": False, "format": "json", "options": {"temperature": temperature},
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
        try:
            r = httpx.post(self.base_url.rstrip("/") + "/api/chat", json=body, timeout=timeout)
        except httpx.HTTPError:
            raise ProviderError("unreachable")
        _raise_for(r)
        return r.json().get("message", {}).get("content", "")


def build_providers() -> dict[str, Provider]:
    def ks(env: str) -> list[KeyState]:
        return [KeyState(k) for k in _keys(env)]

    groq = OpenAICompatible("groq", _models("GROQ_MODELS"), ks("GROQ_API_KEYS"))
    groq.base_url = "https://api.groq.com/openai/v1"
    nvidia = OpenAICompatible("nvidia", _models("NVIDIA_MODELS"), ks("NVIDIA_API_KEYS"))
    nvidia.base_url = os.getenv("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1")
    openrouter = OpenAICompatible("openrouter", _models("OPENROUTER_MODELS"), ks("OPENROUTER_API_KEYS"))
    openrouter.base_url = "https://openrouter.ai/api/v1"
    ollama = Ollama("ollama", _models("OLLAMA_MODELS"), [], needs_key=False)
    ollama.base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    return {
        "gemini": Gemini("gemini", _models("GEMINI_MODELS"), ks("GEMINI_API_KEYS")),
        "groq": groq,
        "nvidia": nvidia,
        "openrouter": openrouter,
        "anthropic": Anthropic("anthropic", _models("ANTHROPIC_MODELS"), ks("ANTHROPIC_API_KEYS")),
        "ollama": ollama,
    }

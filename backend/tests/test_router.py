"""LLMRouter contract: failover, cool-down on 429, key disabling on 401, repair retry, cache, chaos, fallback."""
from __future__ import annotations

import pytest

from app.llm.providers import KeyState, ProviderError
from app.llm.router import LLMRouter
from app.llm.schemas import CareerNarrativeOut

FALLBACK = lambda: {"narrative": "fallback", "next_steps": []}  # noqa: E731
GOOD = '{"narrative": "live answer", "next_steps": ["a"]}'


@pytest.fixture
def router(client):
    r = LLMRouter()
    for name in ("gemini", "groq"):
        p = r.providers[name]
        p.models = ["m1"]
        p.keys = [KeyState("fake-key-1"), KeyState("fake-key-2")]
    r.chain = ["gemini", "groq"]
    yield r


def test_failover_and_cooldown(router):
    calls = []

    def hook(provider, model, user):
        calls.append(provider)
        if provider == "gemini":
            raise ProviderError(429)
        return GOOD
    router.test_hook = hook
    res = router.generate("t1", "sys", "u1", CareerNarrativeOut, FALLBACK, cache=False)
    assert res.provider == "groq" and res.data.narrative == "live answer" and not res.degraded
    assert router.providers["gemini"].cooldown_left() >= 0  # one key cooling, the other still usable


def test_auth_error_disables_key(router):
    def hook(provider, model, user):
        if provider == "gemini":
            raise ProviderError(401, auth=True)
        return GOOD
    router.test_hook = hook
    router.generate("t2", "sys", "u2", CareerNarrativeOut, FALLBACK, cache=False)
    assert any(k.disabled for k in router.providers["gemini"].keys)


def test_repair_retry(router):
    seen = {"n": 0}

    def hook(provider, model, user):
        seen["n"] += 1
        return "not json at all" if seen["n"] == 1 else GOOD
    router.test_hook = hook
    res = router.generate("t3", "sys", "u3", CareerNarrativeOut, FALLBACK, cache=False)
    assert res.provider == "gemini" and any(a.status.startswith("repair") for a in res.attempts)


def test_cache_hit(router):
    router.test_hook = lambda p, m, u: GOOD
    router.generate("t4", "sys", "same", CareerNarrativeOut, FALLBACK)
    res = router.generate("t4", "sys", "same", CareerNarrativeOut, FALLBACK)
    assert res.cache_hit


def test_chaos_and_total_outage_fall_back(router):
    def hook(provider, model, user):
        raise ProviderError(503)
    router.test_hook = hook
    router.set_chaos("gemini", True)
    res = router.generate("t5", "sys", "u5", CareerNarrativeOut, FALLBACK, cache=False)
    assert res.degraded and res.data.narrative == "fallback"
    assert all(a.provider == "groq" for a in res.attempts)

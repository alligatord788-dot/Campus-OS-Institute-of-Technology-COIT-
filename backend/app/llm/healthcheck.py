"""Ping every configured provider/model with a tiny prompt. Prints a pass/fail table (never keys).

Run:  python -m app.llm.healthcheck
"""
from __future__ import annotations

import time

from ..config import settings
from .providers import ProviderError, build_providers


def main() -> int:
    provs = build_providers()
    ok_count = 0
    print(f"{'provider':<11} {'model':<34} {'result':<12} ms")
    for name in settings.llm_chain:
        p = provs.get(name)
        if not p or not p.configured():
            print(f"{name:<11} {'-':<34} {'not set':<12} -")
            continue
        for model in p.models:
            ks = p.next_key()
            t = time.perf_counter()
            try:
                text = p.call(model, ks.key if ks else "", "Reply with JSON only.", 'Return {"ok": true}', 15, 0)
                res = "PASS" if "ok" in (text or "") else "EMPTY"
                ok_count += res == "PASS"
            except ProviderError as e:
                res = f"FAIL {e.status}"
            except Exception as e:  # network
                res = f"FAIL {type(e).__name__}"
            print(f"{name:<11} {model:<34} {res:<12} {int((time.perf_counter() - t) * 1000)}")
    print(f"\n{ok_count} model(s) passing. Features still work without any provider (static fallbacks).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

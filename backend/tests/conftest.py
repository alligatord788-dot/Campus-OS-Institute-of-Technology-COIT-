"""Tests run against a throwaway SQLite file so the dev database is never touched."""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

_tmp = Path(tempfile.mkdtemp(prefix="campusos_test_"))
os.environ["DATABASE_URL"] = f"sqlite:///{(_tmp / 'test.sqlite').as_posix()}"
os.environ.setdefault("DEMO_MODE", "true")
os.environ.setdefault("JWT_SECRET", "test-only-not-a-secret-value-000000000000")
for k in ("GEMINI_API_KEYS", "GROQ_API_KEYS", "NVIDIA_API_KEYS", "OPENROUTER_API_KEYS", "ANTHROPIC_API_KEYS", "OLLAMA_BASE_URL"):
    os.environ[k] = ""  # tests never call real providers

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402


@pytest.fixture(scope="session")
def app():
    from app.main import app as fastapi_app
    return fastapi_app


@pytest.fixture(scope="session")
def client(app):
    with TestClient(app) as c:
        yield c


def login(client, role: str) -> TestClient:
    from fastapi.testclient import TestClient as TC
    c = TC(client.app)
    r = c.post(f"/api/auth/sign-in/{role}", json={"role": role, "email": f"{role}@example.com", "password": "test"})
    assert r.status_code == 200, r.text
    return c


@pytest.fixture(scope="session")
def student(client):
    return login(client, "student")


@pytest.fixture(scope="session")
def faculty(client):
    return login(client, "faculty")


@pytest.fixture(scope="session")
def admin(client):
    return login(client, "admin")

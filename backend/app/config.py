"""Runtime settings, read from backend/.env (never committed)."""
from __future__ import annotations

import os
import secrets
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
REPO_DIR = BACKEND_DIR.parent
load_dotenv(BACKEND_DIR / ".env")


def _list(name: str, default: str = "") -> list[str]:
    return [x.strip() for x in os.getenv(name, default).split(",") if x.strip()]


def _bool(name: str, default: bool) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


@dataclass
class Settings:
    app_env: str = os.getenv("APP_ENV", "development")
    demo_mode: bool = _bool("DEMO_MODE", True)
    demo_password: str = os.getenv("DEMO_PASSWORD", "")
    jwt_secret: str = os.getenv("JWT_SECRET", "")
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./data/runtime/campus.sqlite")
    cors_origins: list[str] = field(default_factory=lambda: _list("CORS_ORIGINS", "http://localhost:3000"))
    feedback_min_k: int = int(os.getenv("FEEDBACK_MIN_K", "5"))
    llm_chain: list[str] = field(default_factory=lambda: _list("LLM_CHAIN", "gemini,groq,nvidia,openrouter,anthropic,ollama"))
    llm_timeout_s: float = float(os.getenv("LLM_TIMEOUT_S", "12"))
    llm_cooldown_s: float = float(os.getenv("LLM_COOLDOWN_S", "60"))
    reference_dir: Path = REPO_DIR / "data" / "reference"
    benchmark_dir: Path = BACKEND_DIR / "data" / "benchmark"
    runtime_dir: Path = BACKEND_DIR / "data" / "runtime"
    registry_dir: Path = BACKEND_DIR / "models" / "registry"

    def __post_init__(self) -> None:
        placeholder = ("generate_", "change_me", "your_", "<")
        if self.jwt_secret.startswith(placeholder) or len(self.jwt_secret) < 32:
            self.jwt_secret = ""
        if self.demo_password.startswith(placeholder):
            self.demo_password = ""
        if not self.jwt_secret:
            if self.app_env == "production":
                # A per-start random secret would sign everyone out on each restart and
                # hide a missing setting, so a live deployment must set its own.
                raise RuntimeError("JWT_SECRET must be set (32+ characters) when APP_ENV=production.")
            # Development: sessions reset on restart. Set JWT_SECRET in .env for stable sessions.
            self.jwt_secret = secrets.token_urlsafe(48)
        if not self.demo_password:
            self.demo_password = secrets.token_urlsafe(16)
        if self.database_url.startswith("sqlite:///./"):
            rel = self.database_url.removeprefix("sqlite:///./")
            self.database_url = f"sqlite:///{(BACKEND_DIR / rel).as_posix()}"
        for d in (self.runtime_dir, self.registry_dir):
            d.mkdir(parents=True, exist_ok=True)


settings = Settings()

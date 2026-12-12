"""Zero-Leak secret scanner. Exit 1 if any tracked/staged file contains a likely secret.

Usage:  python scripts/check_secrets.py [--staged | --all | PATH ...]
"""
from __future__ import annotations
import re, subprocess, sys
from pathlib import Path

PATTERNS = [
    ("anthropic key", r"sk-ant-[A-Za-z0-9_\-]{20,}"),
    ("openai-style key", r"\bsk-[A-Za-z0-9]{20,}"),
    ("google api key", r"AIza[0-9A-Za-z_\-]{35}"),
    ("groq key", r"\bgsk_[A-Za-z0-9]{20,}"),
    ("nvidia key", r"\bnvapi-[A-Za-z0-9_\-]{20,}"),
    ("openrouter key", r"\bsk-or-v1-[A-Za-z0-9]{20,}"),
    ("github token", r"\b(ghp|gho|ghs|ghu)_[A-Za-z0-9]{20,}"),
    ("github pat", r"\bgithub_pat_[A-Za-z0-9_]{20,}"),
    ("private key", r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    ("hardcoded credential", r"(?i)\b(password|passwd|secret|api_key|apikey)\s*[:=]\s*['\"][^'\"\s]{6,}['\"]"),
]
ALLOW_FILES = {".env.example", "backend/.env.example", "frontend/.env.example"}
SKIP_SUFFIX = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".pdf", ".docx", ".zip", ".woff", ".woff2", ".ttf", ".pkl", ".sqlite"}
RX = [(n, re.compile(p)) for n, p in PATTERNS]


def git_files(staged: bool) -> list[str]:
    args = ["git", "diff", "--cached", "--name-only", "--diff-filter=ACMR"] if staged else ["git", "ls-files"]
    out = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False).stdout
    return [l for l in out.splitlines() if l.strip()]


def scan(paths: list[str]) -> int:
    hits = 0
    for p in paths:
        path = Path(p)
        if p.replace("\\", "/") in ALLOW_FILES or path.suffix.lower() in SKIP_SUFFIX or not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for i, line in enumerate(text.splitlines(), 1):
            for name, rx in RX:
                if rx.search(line):
                    hits += 1
                    print(f"[check_secrets] {p}:{i}: possible {name} (value hidden)")
    return hits


def main(argv: list[str]) -> int:
    if not argv or argv[0] == "--all":
        files = git_files(staged=False)
    elif argv[0] == "--staged":
        files = git_files(staged=True)
        for f in files:
            if Path(f).name.startswith(".env") and Path(f).name != ".env.example":
                print(f"[check_secrets] refusing to commit env file: {f}")
                return 1
    else:
        files = [str(p) for a in argv for p in (Path(a).rglob("*") if Path(a).is_dir() else [Path(a)])]
    hits = scan(files)
    if hits:
        print(f"[check_secrets] BLOCKED: {hits} finding(s). Move secrets to .env (git-ignored).")
        return 1
    print(f"[check_secrets] ok ({len(files)} files)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

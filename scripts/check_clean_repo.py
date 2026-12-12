"""Repo-cleanliness scanner (BLUEPRINT §16.8).

Blocks commits / ZIP builds / doc exports whose public artifacts contain terms from the
git-ignored local denylist (.planning/denylist.txt) or links to hackathon-listing sites.
The tracked script never contains the protected terms itself.

Usage: python scripts/check_clean_repo.py [--staged | --all | --message-file F | PATH ...]
"""
from __future__ import annotations
import re, subprocess, sys, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DENYLIST = ROOT / ".planning" / "denylist.txt"
_SITE = "dev" + "post"  # assembled at runtime so this file never matches itself
GENERIC = [re.compile(r"\b" + _SITE + r"\.com\b", re.I), re.compile(r"\." + _SITE + r"\b", re.I)]
SKIP_SUFFIX = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".zip", ".woff", ".woff2", ".ttf", ".pkl", ".sqlite"}


def load_denylist() -> list[re.Pattern]:
    if not DENYLIST.exists():
        print("[check_clean_repo] WARNING: .planning/denylist.txt not found; running generic checks only")
        return []
    pats = []
    for line in DENYLIST.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            pats.append(re.compile(line, re.I))
    return pats


def text_of(path: Path) -> str:
    suf = path.suffix.lower()
    if suf == ".docx":
        with zipfile.ZipFile(path) as z:
            return re.sub(r"<[^>]+>", " ", z.read("word/document.xml").decode("utf-8", "ignore"))
    if suf == ".pdf":
        try:
            from pypdf import PdfReader  # optional dependency (backend venv)
            return "\n".join((p.extract_text() or "") for p in PdfReader(str(path)).pages)
        except Exception:
            return path.read_bytes().decode("latin-1", "ignore")
    return path.read_text(encoding="utf-8", errors="ignore")


def git_files(staged: bool) -> list[str]:
    args = ["git", "diff", "--cached", "--name-only", "--diff-filter=ACMR"] if staged else ["git", "ls-files"]
    out = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=ROOT, check=False).stdout
    return [l for l in out.splitlines() if l.strip()]


def scan(paths: list[Path], rx: list[re.Pattern]) -> int:
    hits = 0
    for path in paths:
        if not path.is_file() or path.suffix.lower() in SKIP_SUFFIX:
            continue
        rel = path.relative_to(ROOT) if path.is_absolute() and ROOT in path.parents else path
        if str(rel).replace("\\", "/").startswith(".planning/"):
            continue
        try:
            text = text_of(path)
        except Exception:
            continue
        for i, line in enumerate(text.splitlines(), 1):
            for r in rx:
                if r.search(line):
                    hits += 1
                    print(f"[check_clean_repo] {rel}:{i}: matches a protected term")
                    break
    return hits


def main(argv: list[str]) -> int:
    rx = GENERIC + load_denylist()
    if argv and argv[0] == "--message-file":
        paths = [Path(argv[1])]
    elif not argv or argv[0] == "--all":
        paths = [ROOT / f for f in git_files(False)] + [p for p in (ROOT / "docs").rglob("*") if p.is_file()]
    elif argv[0] == "--staged":
        paths = [ROOT / f for f in git_files(True)]
    else:
        paths = [p for a in argv for p in (Path(a).rglob("*") if Path(a).is_dir() else [Path(a)])]
    hits = scan(paths, rx)
    if hits:
        print(f"[check_clean_repo] BLOCKED: {hits} finding(s). Keep internal notes in .planning/ only.")
        return 1
    print(f"[check_clean_repo] ok ({len(paths)} files)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

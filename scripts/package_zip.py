"""Build the submission ZIP from tracked files only (git archive), then scan it.

Usage: python scripts/package_zip.py [output.zip]
"""
from __future__ import annotations
import subprocess, sys, tempfile, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    out = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "dist" / "campus-os-submission.zip")
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "archive", "--format=zip", "-o", str(out), "HEAD"], cwd=ROOT, check=True)
    with tempfile.TemporaryDirectory() as tmp:
        zipfile.ZipFile(out).extractall(tmp)
        for script in ("check_secrets.py", "check_clean_repo.py"):
            r = subprocess.run([sys.executable, str(ROOT / "scripts" / script), tmp])
            if r.returncode:
                out.unlink(missing_ok=True)
                print(f"[package_zip] FAILED {script}; ZIP removed")
                return 1
    print(f"[package_zip] ok -> {out} ({out.stat().st_size/1e6:.1f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

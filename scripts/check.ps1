# Runs the test suite, the TypeScript check and both repository scanners.
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
Push-Location backend; .\.venv\Scripts\python.exe -m pytest -q; Pop-Location
Push-Location frontend; pnpm typecheck; Pop-Location
& backend\.venv\Scripts\python.exe scripts\check_secrets.py --all
& backend\.venv\Scripts\python.exe scripts\check_clean_repo.py

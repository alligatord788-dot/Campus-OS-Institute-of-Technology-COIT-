# Campus OS - one-time local setup on Windows (PowerShell 7+ or Windows PowerShell 5.1).
# Run from the repo root:  powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

function Need($cmd, $hint) {
  if (-not (Get-Command $cmd -ErrorAction SilentlyContinue)) { Write-Host "Missing: $cmd. $hint" -ForegroundColor Red; exit 1 }
}
Need python "Install Python 3.12 or newer from python.org and tick 'Add to PATH'."
Need node "Install Node.js 22 LTS from nodejs.org."
if (-not (Get-Command pnpm -ErrorAction SilentlyContinue)) { Write-Host "Installing pnpm via corepack..."; corepack enable; corepack prepare pnpm@10 --activate }

Write-Host "`n[1/5] Python virtual environment" -ForegroundColor Cyan
if (-not (Test-Path "backend\.venv")) { python -m venv backend\.venv }
& backend\.venv\Scripts\python.exe -m pip install --upgrade pip --quiet
& backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt -r backend\requirements-dev.txt --quiet

Write-Host "[2/5] backend\.env (secrets generated locally, never committed)" -ForegroundColor Cyan
if (-not (Test-Path "backend\.env")) {
  $jwt = & backend\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
  $pw = & backend\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(12))"
  (Get-Content backend\.env.example) -replace '^JWT_SECRET=.*', "JWT_SECRET=$jwt" -replace '^DEMO_PASSWORD=.*', "DEMO_PASSWORD=$pw" | Set-Content backend\.env -Encoding utf8
  Write-Host "  Created backend\.env. Add your LLM keys there (optional - every AI feature has an offline fallback)."
} else { Write-Host "  backend\.env already exists - left unchanged." }

Write-Host "[3/5] frontend\.env.local" -ForegroundColor Cyan
if (-not (Test-Path "frontend\.env.local")) { Copy-Item frontend\.env.example frontend\.env.local }

Write-Host "[4/5] Frontend packages" -ForegroundColor Cyan
Push-Location frontend; pnpm install --frozen-lockfile; Pop-Location

Write-Host "[5/5] Git hooks (secret + cleanliness scanners run before every commit)" -ForegroundColor Cyan
if (-not (Test-Path ".git")) { git init | Out-Null }
git config core.hooksPath .githooks

Write-Host "`nDone. Start the app with:  powershell -ExecutionPolicy Bypass -File scripts\run.ps1" -ForegroundColor Green

# Starts the API (port 8000) and the web app (port 3000) in two windows, then opens the browser when both answer.
$root = Split-Path -Parent $PSScriptRoot
$venvPy = Join-Path $root "backend\.venv\Scripts\python.exe"
if (-not (Test-Path $venvPy) -or -not (Test-Path (Join-Path $root "frontend\node_modules"))) {
  Write-Host "Setup has not finished yet. Run scripts\setup.cmd first (it installs Python packages and frontend packages)." -ForegroundColor Red
  exit 1
}
if (-not (Get-Command pnpm -ErrorAction SilentlyContinue)) {
  $npmBin = Join-Path $env:APPDATA "npm"
  if (Test-Path (Join-Path $npmBin "pnpm.cmd")) { $env:Path += ";$npmBin" } else { Write-Host "pnpm not found. Run scripts\setup.cmd again." -ForegroundColor Red; exit 1 }
}

Start-Process powershell -ArgumentList "-NoExit", "-Command", "`$host.UI.RawUI.WindowTitle='Campus OS API'; Set-Location '$root\backend'; & '$venvPy' -m uvicorn app.main:app --reload --port 8000"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "`$host.UI.RawUI.WindowTitle='Campus OS Web'; `$env:NEXT_TELEMETRY_DISABLED='1'; `$env:Path='$env:Path'; Set-Location '$root\frontend'; pnpm dev"

function Wait-Url($url, $name, $seconds) {
  for ($i = 0; $i -lt $seconds; $i++) {
    try { $r = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 2; if ($r.StatusCode -lt 500) { return $true } } catch { }
    Start-Sleep -Seconds 1
  }
  Write-Host "$name did not start within $seconds s - check its window for the error." -ForegroundColor Red
  return $false
}

Write-Host "Starting... the first start seeds demo data and trains the models (about 30 s)."
$api = Wait-Url "http://localhost:8000/api/health" "API" 120
$web = Wait-Url "http://localhost:3000/login" "Web app" 120
if ($api -and $web) {
  Start-Process "http://localhost:3000"
  Write-Host "Ready.  Web: http://localhost:3000   API docs: http://localhost:8000/api/docs" -ForegroundColor Green
  Write-Host "Close the two 'Campus OS' windows to stop."
}

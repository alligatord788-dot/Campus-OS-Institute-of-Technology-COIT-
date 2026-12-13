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

# Install anything new since the last run (package lists change between versions).
$stamp = Join-Path $root "frontend\node_modules\.campus-lock"
$lock = Join-Path $root "frontend\pnpm-lock.yaml"
$lockHash = (Get-FileHash $lock).Hash
if (-not (Test-Path $stamp) -or (Get-Content $stamp -ErrorAction SilentlyContinue) -ne $lockHash) {
  Write-Host "Updating frontend packages..."
  Push-Location (Join-Path $root "frontend"); pnpm install --frozen-lockfile; $ok = $LASTEXITCODE -eq 0; Pop-Location
  if ($ok) { Set-Content -Path $stamp -Value $lockHash } else { Write-Host "pnpm install failed - see the messages above." -ForegroundColor Red; exit 1 }
}
$reqStamp = Join-Path $root "backend\.venv\.campus-req"
$reqHash = (Get-FileHash (Join-Path $root "backend\requirements.txt")).Hash
if (-not (Test-Path $reqStamp) -or (Get-Content $reqStamp -ErrorAction SilentlyContinue) -ne $reqHash) {
  Write-Host "Updating Python packages..."
  & $venvPy -m pip install -q -r (Join-Path $root "backend\requirements.txt")
  if ($LASTEXITCODE -eq 0) { Set-Content -Path $reqStamp -Value $reqHash } else { Write-Host "pip install failed - see the messages above." -ForegroundColor Red; exit 1 }
}

# A server from an earlier run may still hold the ports; stop it so the new one can start.
function Free-Port($port, $names) {
  $conns = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
  foreach ($c in $conns) {
    $p = Get-Process -Id $c.OwningProcess -ErrorAction SilentlyContinue
    if (-not $p) { continue }
    if ($names -contains $p.ProcessName) {
      Write-Host "Stopping an earlier $($p.ProcessName) server on port $port (PID $($p.Id))..."
      Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue
    } else {
      Write-Host "Port $port is used by another program: $($p.ProcessName) (PID $($p.Id)). Close it, then run this again." -ForegroundColor Red
      exit 1
    }
  }
}
Free-Port 3000 @("node")
Free-Port 8000 @("python", "python3", "uvicorn")
Start-Sleep -Milliseconds 500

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

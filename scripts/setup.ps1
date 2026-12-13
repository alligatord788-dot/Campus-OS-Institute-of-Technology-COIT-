# Campus OS - one-time local setup on Windows (Windows PowerShell 5.1 or PowerShell 7+).
# Double-click scripts\setup.cmd, or run from the repo root:
#   powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
# Native tools write progress to stderr, so exit codes are checked instead of treating stderr as failure.
$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

function Fail($msg) { Write-Host "`n$msg" -ForegroundColor Red; exit 1 }
function Refresh-Path {
  $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")
}
function Ask($question) {
  $a = Read-Host "$question [Y/n]"
  return ($a -eq "" -or $a -match "^[Yy]")
}
function Have-Winget { return [bool](Get-Command winget -ErrorAction SilentlyContinue) }

# Returns the path of a real Python >= 3.12 (ignores the Microsoft Store "python" shortcut).
# Looks in: the py launcher, the registry entries Python's installers write, the usual install folders, and PATH.
function Find-Python([switch]$ShowChecks) {
  $candidates = New-Object System.Collections.Generic.List[string]
  if (Get-Command py -ErrorAction SilentlyContinue) {
    foreach ($v in @("-3.13", "-3.12", "-3")) {
      $out = & py $v -c "import sys; print(sys.executable)" 2>$null
      $code = $LASTEXITCODE
      $p = @($out)[0]
      if ($code -eq 0 -and $p) { $candidates.Add($p.Trim()) }
    }
  }
  foreach ($hive in @("HKCU:\Software\Python\PythonCore", "HKLM:\Software\Python\PythonCore", "HKLM:\Software\WOW6432Node\Python\PythonCore")) {
    if (Test-Path $hive) {
      Get-ChildItem $hive -ErrorAction SilentlyContinue | ForEach-Object {
        $ip = Join-Path $_.PSPath "InstallPath"
        if (Test-Path $ip) {
          $k = Get-ItemProperty $ip -ErrorAction SilentlyContinue
          if ($k.ExecutablePath) { $candidates.Add($k.ExecutablePath) }
          if ($k."(default)") { $candidates.Add((Join-Path $k."(default)" "python.exe")) }
        }
      }
    }
  }
  foreach ($dir in @("$env:LOCALAPPDATA\Programs\Python", "$env:ProgramFiles", "${env:ProgramFiles(x86)}", "C:\")) {
    if ($dir -and (Test-Path $dir)) {
      Get-ChildItem $dir -Directory -Filter "Python3*" -ErrorAction SilentlyContinue | Sort-Object Name -Descending |
        ForEach-Object { $candidates.Add((Join-Path $_.FullName "python.exe")) }
    }
  }
  Get-Command python, python3 -All -ErrorAction SilentlyContinue | Where-Object { $_.Source -notlike "*WindowsApps*" } |
    ForEach-Object { $candidates.Add($_.Source) }
  foreach ($exe in ($candidates | Select-Object -Unique)) {
    if (-not (Test-Path $exe)) { if ($ShowChecks) { Write-Host "  checked $exe - missing" }; continue }
    # Capture all output first: piping a native program into Select-Object -First stops it early
    # and makes $LASTEXITCODE look like a failure in Windows PowerShell 5.1.
    $out = & $exe -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>$null
    $ver = "$(@($out)[0])".Trim()
    if ($ver -match '^\d+\.\d+$' -and ([version]$ver -ge [version]"3.12")) { return $exe }
    if ($ShowChecks) { Write-Host "  checked $exe - version '$ver' not usable" }
  }
  return $null
}

function Node-Ok {
  if (-not (Get-Command node -ErrorAction SilentlyContinue)) { return $false }
  $v = (& node --version 2>$null) -replace "^v", ""
  return ($v -and ([version]($v.Split("-")[0]) -ge [version]"20.9"))
}

Write-Host "Campus OS setup`n" -ForegroundColor Cyan

# ---- Python ----
$python = Find-Python
if (-not $python) {
  Write-Host "Python 3.12+ was not found. (The 'python' command on this PC is only the Microsoft Store shortcut.)" -ForegroundColor Yellow
  if ((Have-Winget) -and (Ask "Install Python 3.13 for your user account now with winget?")) {
    winget install -e --id Python.Python.3.13 --scope user --accept-package-agreements --accept-source-agreements
    Refresh-Path
    $python = Find-Python
    if (-not $python) {
      # winget may report an existing install whose files are gone or not registered: reinstall it cleanly.
      Write-Host "winget lists Python 3.13 as installed, but no working python.exe was found. Reinstalling..." -ForegroundColor Yellow
      winget install -e --id Python.Python.3.13 --scope user --force --accept-package-agreements --accept-source-agreements
      Refresh-Path
      $python = Find-Python
    }
  }
  if (-not $python) {
    Write-Host "Locations checked:"; Find-Python -ShowChecks | Out-Null
    Fail "Install Python 3.13 from https://www.python.org/downloads/ (tick 'Add python.exe to PATH'), then run setup again."
  }
}
Write-Host "Python: $python ($(& $python --version))"

# ---- Node.js ----
if (-not (Node-Ok)) {
  Write-Host "Node.js 20.9+ was not found." -ForegroundColor Yellow
  if ((Have-Winget) -and (Ask "Install Node.js LTS now with winget? (Windows may ask for permission)")) {
    winget install -e --id OpenJS.NodeJS.LTS --accept-package-agreements --accept-source-agreements
    Refresh-Path
  }
  if (-not (Node-Ok)) { Fail "Install Node.js 22 LTS from https://nodejs.org/, open a NEW terminal, then run setup again." }
}
Write-Host "Node.js: $(& node --version)"

# ---- pnpm ----
if (-not (Get-Command pnpm -ErrorAction SilentlyContinue)) {
  Write-Host "Installing pnpm..."
  & npm install -g pnpm@10 2>$null | Out-Null
  Refresh-Path
  if (-not (Get-Command pnpm -ErrorAction SilentlyContinue)) {
    $npmBin = Join-Path $env:APPDATA "npm"
    if (Test-Path (Join-Path $npmBin "pnpm.cmd")) { $env:Path += ";$npmBin" }
  }
  if (-not (Get-Command pnpm -ErrorAction SilentlyContinue)) { Fail "Could not install pnpm. Run 'npm install -g pnpm@10' and try again." }
}
Write-Host "pnpm: $(& pnpm --version)"

Write-Host "`n[1/5] Python virtual environment and packages (2-4 min the first time)" -ForegroundColor Cyan
if (-not (Test-Path "backend\.venv\Scripts\python.exe")) {
  & $python -m venv backend\.venv
  if ($LASTEXITCODE -ne 0) { Fail "Could not create backend\.venv." }
}
$venvPy = "backend\.venv\Scripts\python.exe"
& $venvPy -m pip install --upgrade pip --quiet --disable-pip-version-check
& $venvPy -m pip install -r backend\requirements-dev.txt --quiet --disable-pip-version-check
if ($LASTEXITCODE -ne 0) { Fail "pip install failed - see the messages above." }

Write-Host "[2/5] backend\.env (secrets generated locally, never committed)" -ForegroundColor Cyan
if (-not (Test-Path "backend\.env")) {
  $jwt = (& $venvPy -c "import secrets; print(secrets.token_urlsafe(48))").Trim()
  $pw = (& $venvPy -c "import secrets; print(secrets.token_urlsafe(12))").Trim()
  $lines = (Get-Content backend\.env.example) -replace '^JWT_SECRET=.*', "JWT_SECRET=$jwt" -replace '^DEMO_PASSWORD=.*', "DEMO_PASSWORD=$pw"
  [IO.File]::WriteAllLines((Join-Path $root "backend\.env"), $lines)   # UTF-8 without BOM
  Write-Host "  Created backend\.env. AI keys are optional - add them there later."
} else { Write-Host "  backend\.env already exists - left unchanged." }

Write-Host "[3/5] frontend\.env.local" -ForegroundColor Cyan
if (-not (Test-Path "frontend\.env.local")) { Copy-Item frontend\.env.example frontend\.env.local }

Write-Host "[4/5] Frontend packages (1-3 min the first time)" -ForegroundColor Cyan
Push-Location frontend
& pnpm install --frozen-lockfile
$code = $LASTEXITCODE
Pop-Location
if ($code -ne 0) { Fail "pnpm install failed - see the messages above." }

Write-Host "[5/5] Git hooks (secret + cleanliness scanners run before every commit)" -ForegroundColor Cyan
if (Get-Command git -ErrorAction SilentlyContinue) {
  if (-not (Test-Path ".git")) { git init | Out-Null }
  git config core.hooksPath .githooks
} else { Write-Host "  Git not found - install Git for Windows before committing, then run: git config core.hooksPath .githooks" -ForegroundColor Yellow }

Write-Host "`nSetup complete. Start the app with scripts\run.cmd (or: powershell -ExecutionPolicy Bypass -File scripts\run.ps1)" -ForegroundColor Green

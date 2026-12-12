# Wipes the local database and reseeds the deterministic demo data. Stop the API first.
$root = Split-Path -Parent $PSScriptRoot
Set-Location "$root\backend"
Remove-Item data\runtime\campus.sqlite* -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe -m app.seed.seed | Out-Null
Write-Host "Demo data reset. Models retrain automatically on the next API start."

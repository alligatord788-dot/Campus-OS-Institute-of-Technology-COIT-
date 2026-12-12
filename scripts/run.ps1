# Starts the API (port 8000) and the web app (port 3000) in two windows.
$root = Split-Path -Parent $PSScriptRoot
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$root\backend'; .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$root\frontend'; pnpm dev"
Start-Sleep -Seconds 8
Start-Process "http://localhost:3000"
Write-Host "API: http://localhost:8000/api/docs   Web: http://localhost:3000"

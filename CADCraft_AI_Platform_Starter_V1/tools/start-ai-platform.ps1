$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$api = Join-Path $root "ai-platform"
if (-not (Test-Path (Join-Path $api "app\main.py"))) {
  Write-Error "ai-platform/app/main.py not found. Run from CADCraft root after copying starter files."
}
$venv = Join-Path $root ".venv-ai"
if (-not (Test-Path $venv)) { py -3.11 -m venv $venv }
& (Join-Path $venv "Scripts\python.exe") -m pip install --upgrade pip
& (Join-Path $venv "Scripts\pip.exe") install -r (Join-Path $api "requirements.txt")
if (-not (Test-Path (Join-Path $api ".env"))) {
  Copy-Item (Join-Path $api ".env.example") (Join-Path $api ".env")
}
& (Join-Path $venv "Scripts\python.exe") -m uvicorn app.main:app --app-dir $api --host 127.0.0.1 --port 8787 --reload

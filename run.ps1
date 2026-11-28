# One-command local launch for Windows: sets up on first run, then serves http://127.0.0.1:8765
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
if (-not (Test-Path .venv)) { python -m venv .venv; .\.venv\Scripts\pip install -r requirements.txt }
if (-not (Test-Path web\dist)) { Push-Location web; npm install; npm run build; Pop-Location }
.\.venv\Scripts\python -m engine serve

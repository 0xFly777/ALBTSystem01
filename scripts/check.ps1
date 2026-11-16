$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
Set-Location (Split-Path -Parent $PSScriptRoot)

& ./.venv/Scripts/python.exe -m pytest tests/backend
npm.cmd --prefix frontend run typecheck
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run build
foreach ($ignored in '.env', '.venv/Scripts/python.exe', 'frontend/node_modules/test', 'database.sqlite3', 'run.log', 'backups/test.zip', 'exports/test.csv', 'secret.pem') {
    git check-ignore -- $ignored
}

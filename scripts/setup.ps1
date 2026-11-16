$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
Set-Location (Split-Path -Parent $PSScriptRoot)

$python = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python313\python.exe'
if (-not (Test-Path -LiteralPath $python)) {
    $python = (Get-Command python.exe -ErrorAction Stop).Source
}
& $python -c 'import sys; assert sys.version_info[:2] == (3, 13), "CPython 3.13 is required"'
if (-not (Test-Path -LiteralPath '.venv/Scripts/python.exe')) {
    & $python -m venv .venv
}
& ./.venv/Scripts/python.exe -m pip install -r backend/requirements.lock
& ./.venv/Scripts/python.exe -m pip check
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run build

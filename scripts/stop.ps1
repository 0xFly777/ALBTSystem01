$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root '.venv\Scripts\python.exe'
$listener = Get-NetTCPConnection -LocalAddress 127.0.0.1 -LocalPort 9058 -State Listen -ErrorAction SilentlyContinue
if (-not $listener) {
    Write-Host 'No ALBTSystem listener on 127.0.0.1:9058.'
    exit 0
}
$process = Get-CimInstance Win32_Process -Filter "ProcessId = $($listener.OwningProcess)"
$command = $process.CommandLine
$basePython = $null
$venvConfig = Join-Path $root '.venv/pyvenv.cfg'
if (Test-Path -LiteralPath $venvConfig) {
    $basePython = (Select-String -LiteralPath $venvConfig -Pattern '^executable = (.+)$').Matches.Groups[1].Value
}
$parent = Get-CimInstance Win32_Process -Filter "ProcessId = $($process.ParentProcessId)"
$belongsToCheckout = $process.ExecutablePath -eq $python -or (
    $basePython -and $process.ExecutablePath -eq $basePython -and $parent.ExecutablePath -eq $python
)
if (-not $belongsToCheckout -or $command -notmatch '(?i)(?:^|\s)-m\s+uvicorn\s+backend\.app\.main:app\s+--host\s+127\.0\.0\.1\s+--port\s+9058\s+--no-proxy-headers(?:\s|$)') {
    throw "PID $($listener.OwningProcess) could not be verified as this checkout's ALBTSystem process."
}
$target = Get-Process -Id $process.ProcessId
if ([Math]::Abs(($target.StartTime - $process.CreationDate).TotalMilliseconds) -ge 1) {
    throw "Process changed before shutdown."
}
Stop-Process -InputObject $target

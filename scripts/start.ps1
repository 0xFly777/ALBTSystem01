param([switch]$MarketData)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
Set-Location (Split-Path -Parent $PSScriptRoot)

foreach ($required in '.venv/Scripts/python.exe', 'frontend/dist/index.html') {
    if (-not (Test-Path -LiteralPath $required)) {
        throw "Missing $required. Run scripts/setup.ps1."
    }
}

$listener = [Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback, 9058)
try {
    $listener.ExclusiveAddressUse = $true
    $listener.Start()
} catch {
    $owners = Get-NetTCPConnection -LocalPort 9058 -State Listen -ErrorAction SilentlyContinue
    foreach ($owner in $owners) {
        $processName = (Get-Process -Id $owner.OwningProcess -ErrorAction SilentlyContinue).ProcessName
        Write-Warning "Port 9058: $($owner.LocalAddress) PID $($owner.OwningProcess) $processName"
    }
    throw "Cannot bind 127.0.0.1:9058. $($_.Exception.Message)"
} finally {
    $listener.Stop()
}

Write-Host 'ALBTSystem http://127.0.0.1:9058 (Ctrl+C to stop)'
$previous = $env:ALBT_MARKET_DATA
try {
    if ($MarketData) { $env:ALBT_MARKET_DATA = '1' }
    & ./.venv/Scripts/python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 9058 --no-proxy-headers
} finally {
    $env:ALBT_MARKET_DATA = $previous
}

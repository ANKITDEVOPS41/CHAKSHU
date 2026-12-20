$ErrorActionPreference = 'Stop'
$frontend = Join-Path $PSScriptRoot 'frontend'
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) { $python = (Get-Command python.exe).Source }
$node = (Get-Command node.exe).Source
if (-not (Test-Path -LiteralPath (Join-Path $frontend 'node_modules\vite\bin\vite.js'))) {
    throw 'Missing frontend packages. Run npm ci in frontend first.'
}

function Get-ChakshuEndpoint([string]$Uri) {
    try { return (Invoke-WebRequest -UseBasicParsing -Uri $Uri -TimeoutSec 2).Content }
    catch { return $null }
}

$api = 'http://127.0.0.1:8000'
$consoleUrl = 'http://127.0.0.1:5173'
$startedHere = @()
$logs = Join-Path ([System.IO.Path]::GetTempPath()) "chakshu-$PID"
New-Item -Force -ItemType Directory -Path $logs | Out-Null
function Start-ChakshuService($Name, $Program, $Arguments, $Directory, $Url, $Pattern) {
    if ((Get-ChakshuEndpoint $Url) -match $Pattern) {
        Write-Host "  $Name already running"
        return
    }
    $stderr = Join-Path $logs "$Name.err.log"
    $process = Start-Process -FilePath $Program -ArgumentList $Arguments -WorkingDirectory $Directory -PassThru -WindowStyle Hidden -RedirectStandardError $stderr -RedirectStandardOutput (Join-Path $logs "$Name.out.log")
    $script:startedHere += $process
    $deadline = (Get-Date).AddSeconds(45)
    do {
        if ($process.HasExited) { break }
        if ((Get-ChakshuEndpoint $Url) -match $Pattern) {
            Write-Host "  $Name ready"
            return
        }
        Start-Sleep -Milliseconds 250
    } while ((Get-Date) -lt $deadline)
    throw "$Name failed to start. Check port availability and $stderr"
}

try {
    Write-Host 'CHAKSHU | Starting local simulation console'
    Start-ChakshuService 'FastAPI' $python '-m uvicorn backend.main:app --host 127.0.0.1 --port 8000' $PSScriptRoot "$api/api/health" '"offline_capable"\s*:\s*true'
    $health = (Get-ChakshuEndpoint "$api/api/health") | ConvertFrom-Json
    if ($health.status -ne 'ok' -or $health.processing_hz -ne 10) { throw 'Unexpected API health response.' }
    Start-ChakshuService 'Vite' $node 'node_modules/vite/bin/vite.js --host 127.0.0.1 --port 5173 --strictPort' $frontend $consoleUrl '<title>CHAKSHU'
    $proxy = (Get-ChakshuEndpoint "$consoleUrl/api/health") | ConvertFrom-Json
    if ($proxy.status -ne 'ok') { throw 'Vite API proxy did not return healthy status.' }
    Write-Host "Open $consoleUrl/ in your browser"
    Write-Host "API health  $api/api/health  |  $($health.processing_hz) Hz"
    Write-Host "Logs  $logs"
} catch {
    foreach ($process in $startedHere) {
        if (-not $process.HasExited) { Stop-Process -InputObject $process }
    }
    throw
}
if ($startedHere.Count) {
    Write-Host "Stop services launched here with  Stop-Process -Id $($startedHere.Id -join ',')"
}

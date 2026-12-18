[CmdletBinding()]
param(
    [Parameter(Position=0)]
    [ValidateSet('setup','run','test','stop')]
    [string]$Action = 'run',
    [string]$PgBin,
    [ValidateRange(1,65535)][int]$WebPort = 8000,
    [string]$Python
)
$ErrorActionPreference = 'Stop'
$priorPath = $env:PATH
$priorProfile = $env:NEWDOUBAN_PROFILE
Push-Location (Split-Path -Parent $PSScriptRoot)
try {
    if ($PgBin) { $env:PATH = (Resolve-Path -LiteralPath $PgBin).Path + [IO.Path]::PathSeparator + $env:PATH }
    if (!$Python) {
        $Python = if (Test-Path .venv\Scripts\python.exe) { '.\.venv\Scripts\python.exe' } else { 'python' }
    }
    function Invoke-DoubanModule([string]$ModuleName, [string[]]$ModuleArguments) {
        & $Python -B -X utf8 -u -m $ModuleName @ModuleArguments
        if ($LASTEXITCODE -ne 0) { throw "$ModuleName failed (exit $LASTEXITCODE)" }
    }
    $env:NEWDOUBAN_PROFILE = 'real'
    if ($Action -eq 'test') {
        $name = 'run_' + [guid]::NewGuid().ToString('N')
        $evidenceRoot = Join-Path (Split-Path -Parent (Get-Location).Path) 'NewDouban-materials\test-runs'
        Write-Host ("Evidence: " + (Join-Path $evidenceRoot $name))
        Invoke-DoubanModule 'tests.p16' @($name)
    } elseif ($Action -eq 'stop') {
        Invoke-DoubanModule 'scripts.local_db' @('stop')
    } else {
        Invoke-DoubanModule 'scripts.local_db' @('setup')
        Invoke-DoubanModule 'scripts.import_data' @()
        Invoke-DoubanModule 'scripts.seed_demo' @()
        if ($Action -eq 'run') {
            Invoke-DoubanModule 'uvicorn' @('app.main:app','--host','127.0.0.1','--port',"$WebPort")
        }
    }
} finally {
    $env:NEWDOUBAN_PROFILE = $priorProfile
    $env:PATH = $priorPath
    Pop-Location
}

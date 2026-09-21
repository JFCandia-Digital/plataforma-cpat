# Windows — mismo camino que scripts\dev-up.cmd
Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
if (Get-Command py -ErrorAction SilentlyContinue) {
    & py -3.13 -c "import sys" 2>$null
    if ($LASTEXITCODE -eq 0) {
        & py -3.13 scripts\dev_up.py @args
        exit $LASTEXITCODE
    }
    & py -3 scripts\dev_up.py @args
    exit $LASTEXITCODE
}
if (Get-Command python -ErrorAction SilentlyContinue) {
    & python scripts\dev_up.py @args
    exit $LASTEXITCODE
}
Write-Error "No encuentro Python. Instala 3.13 desde https://www.python.org/downloads/windows/ (marca Add python.exe to PATH)."

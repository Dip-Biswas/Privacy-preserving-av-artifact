# E2 (Reproduced): recompute every prevalence claim of the paper from data/.
# Windows version of scripts/reproduce_paper.sh; both run the same checks.
#
# Usage (from the repository root, Windows PowerShell 5.1 or PowerShell 7):
#   powershell -ExecutionPolicy Bypass -File scripts\reproduce_paper.ps1
$ErrorActionPreference = 'Stop'
$env:PYTHONUTF8 = '1'
$Root = Split-Path -Parent $PSScriptRoot

# Run a native command and stop on a non-zero exit code.
# uv and Python report progress on stderr. Windows PowerShell 5.1 turns
# redirected stderr into error records, so it is passed on as plain text.
function Invoke-Native {
    $ErrorActionPreference = 'Continue'
    $exe, $rest = $args
    & $exe @rest 2>&1 | ForEach-Object { "$_" }
    if ($LASTEXITCODE -ne 0) { throw "command failed with exit code ${LASTEXITCODE}: $exe $rest" }
}

Push-Location (Join-Path $Root 'analysis')
try {
    Invoke-Native uv sync --frozen

    Write-Host '==> data integrity'
    Invoke-Native uv run --frozen python -m prevalence.artifact_checks checksums --data "$Root\data"

    Write-Host "==> crawl targets: every crawled hostname is in its region's target list"
    Invoke-Native uv run --frozen python -m prevalence.artifact_checks targets --data "$Root\data"

    Write-Host '==> E2: paper claims (Tables 2-3, Sec. 5.2/6.2, Figure 2)'
    Invoke-Native uv run --frozen python -m prevalence.reproduce --data "$Root\data" --out "$Root\outputs"

    Write-Host "==> results in $Root\outputs (claims.md, table2.csv, table3.csv, figure2_*.pdf)"
}
finally {
    Pop-Location
}

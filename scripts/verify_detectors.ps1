# E3 (Reproduced): re-run the detectors on the archived HTML of flagged pages
# and compare with the released per-site CSVs.
# Windows version of scripts/verify_detectors.sh; both run the same checks.
#
# Usage (from the repository root, Windows PowerShell 5.1 or PowerShell 7):
#   powershell -ExecutionPolicy Bypass -File scripts\verify_detectors.ps1 ARCHIVE_DIR [SAMPLE]
# ARCHIVE_DIR holds the nine downloaded flagged-pages-{code}.tar.gz files; a
# missing or corrupt archive, or a flagged page missing from an archive, fails
# the run. SAMPLE pages per region (default 300; 0 = every flagged page).
# $env:WORKERS sets the number of parallel detector processes (default: up to 4).
param(
    [Parameter(Mandatory = $true)] [string] $ArchiveDir,
    [int] $Sample = 300
)
$ErrorActionPreference = 'Stop'
$env:PYTHONUTF8 = '1'
$Root = Split-Path -Parent $PSScriptRoot
$Arch = (Resolve-Path $ArchiveDir).Path

# Run a native command and stop on a non-zero exit code.
# uv and Python report progress on stderr. Windows PowerShell 5.1 turns
# redirected stderr into error records, so it is passed on as plain text.
function Invoke-Native {
    $ErrorActionPreference = 'Continue'
    $exe, $rest = $args
    & $exe @rest 2>&1 | ForEach-Object { "$_" }
    if ($LASTEXITCODE -ne 0) { throw "command failed with exit code ${LASTEXITCODE}: $exe $rest" }
}

$extra = @()
if ($env:WORKERS) { $extra = @('--workers', $env:WORKERS) }

Push-Location (Join-Path $Root 'analysis')
try {
    Invoke-Native uv sync --frozen
    Invoke-Native uv run --frozen python -m prevalence.verify_detectors --archives $Arch `
        --data "$Root\data" --out "$Root\outputs" --sample $Sample @extra
}
finally {
    Pop-Location
}

# E1 (Functional): install the analysis environment, run all tests, run the
# detector pipeline on the bundled fixture pages, and crawl the three-origin
# example list with headless Chrome.
# Windows version of scripts/smoke_test.sh; both run the same checks.
#
# Usage (from the repository root, Windows PowerShell 5.1 or PowerShell 7):
#   powershell -ExecutionPolicy Bypass -File scripts\smoke_test.ps1
# Set $env:SKIP_CRAWL = '1' first to skip the live crawl (no Chrome / no network).
$ErrorActionPreference = 'Stop'
$env:PYTHONUTF8 = '1'
$Root = Split-Path -Parent $PSScriptRoot
$Out = Join-Path $Root 'outputs\smoke'

# Run a native command and stop on a non-zero exit code.
# uv and Python report progress on stderr. Windows PowerShell 5.1 turns
# redirected stderr into error records, so it is passed on as plain text.
function Invoke-Native {
    $ErrorActionPreference = 'Continue'
    $exe, $rest = $args
    & $exe @rest 2>&1 | ForEach-Object { "$_" }
    if ($LASTEXITCODE -ne 0) { throw "command failed with exit code ${LASTEXITCODE}: $exe $rest" }
}

if (Test-Path $Out) { Remove-Item -Recurse -Force $Out }
New-Item -ItemType Directory -Force (Join-Path $Out 'pages') | Out-Null

Push-Location (Join-Path $Root 'analysis')
try {
    Write-Host '==> analysis environment'
    Invoke-Native uv sync --frozen

    Write-Host '==> unit and end-to-end tests'
    Invoke-Native uv run --frozen pytest -q

    Write-Host '==> detectors on fixture pages'
    Copy-Item 'prevalence\fixtures\*.html' (Join-Path $Out 'pages')
    Invoke-Native uv run --frozen python -m prevalence.main --input-dir "$Out\pages" --output-dir "$Out\json" -n 1 -w 0
    Invoke-Native uv run --frozen python -m prevalence.combine -i "$Out\json" -o "$Out\fixtures.csv"
    Invoke-Native uv run --frozen python -m prevalence.artifact_checks fixtures "$Out\fixtures.csv"
}
finally {
    Pop-Location
}

if ($env:SKIP_CRAWL -eq '1') {
    Write-Host '==> crawl skipped (SKIP_CRAWL=1)'
}
else {
    Write-Host '==> crawler: three example origins'
    [IO.File]::WriteAllText("$Out\seed.txt", "deadbeefdeadbeefdeadbeefdeadbeef`n")
    Push-Location (Join-Path $Root 'crawl\crawler')
    try {
        Invoke-Native uv sync --frozen
        # Xvfb is Linux-only; on Windows the crawler runs headless Chrome.
        Invoke-Native uv run --frozen python main.py ..\lists\example-domains.csv -n 1 -w 0 `
            --seed-file "$Out\seed.txt" --container-output-dir "$Out\crawl" --num-targets 3 --no-xvfb
    }
    finally {
        Pop-Location
    }
    Push-Location (Join-Path $Root 'analysis')
    try {
        Invoke-Native uv run --frozen python -m prevalence.artifact_checks crawl-count "$Out\crawl" --expect 3
    }
    finally {
        Pop-Location
    }
}
Write-Host '==> smoke test passed'

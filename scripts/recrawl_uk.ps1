# E4 (Functional, C5): re-crawl the UK sites on which the paper detected a
# named provider, run the detectors on the new pages, and compare with the
# released UK result. Chrome runs headless (Xvfb is Linux-only).
# Windows version of scripts/recrawl_uk.sh; both run the same steps.
#
# Usage (from the repository root, Windows PowerShell 5.1 or PowerShell 7):
#   powershell -ExecutionPolicy Bypass -File scripts\recrawl_uk.ps1
# $env:WORKERS sets the number of parallel Chrome instances (default 4).
$ErrorActionPreference = 'Stop'
$env:PYTHONUTF8 = '1'
$Root = Split-Path -Parent $PSScriptRoot
$Out = Join-Path $Root 'outputs'
$Workers = 4
if ($env:WORKERS) { $Workers = [int]$env:WORKERS }
$Released = Join-Path $Root 'data\prevalence\gb_prevalence.csv.gz'

# Run a native command and stop on a non-zero exit code.
# uv and Python report progress on stderr. Windows PowerShell 5.1 turns
# redirected stderr into error records, so it is passed on as plain text.
function Invoke-Native {
    $ErrorActionPreference = 'Continue'
    $exe, $rest = $args
    & $exe @rest 2>&1 | ForEach-Object { "$_" }
    if ($LASTEXITCODE -ne 0) { throw "command failed with exit code ${LASTEXITCODE}: $exe $rest" }
}

New-Item -ItemType Directory -Force $Out | Out-Null
foreach ($d in 'recrawl', 'recrawl-json') {
    if (Test-Path "$Out\$d") { Remove-Item -Recurse -Force "$Out\$d" }
}

Write-Host '==> crawl list: named-provider sites of the released UK crawl'
Push-Location (Join-Path $Root 'analysis')
try {
    Invoke-Native uv sync --frozen
    Invoke-Native uv run --frozen python -m prevalence.summarize $Released --named-targets "$Out\gb-named.csv"
}
finally {
    Pop-Location
}
$N = (Get-Content "$Out\gb-named.csv" | Measure-Object -Line).Lines - 1

Write-Host '==> connectivity check'
[IO.File]::WriteAllText("$Out\seed.txt", "deadbeefdeadbeefdeadbeefdeadbeef`n")
Push-Location (Join-Path $Root 'crawl\crawler')
try {
    Invoke-Native uv sync --frozen

    # Before the hour-long crawl: report the country the sites will see, and load
    # one page with the crawler's Chrome, so a machine whose Chrome cannot reach
    # the web stops here and not after 607 page-load timeouts.
    $Country = ''
    try { $Country = ("" + (Invoke-RestMethod -TimeoutSec 15 -Uri 'https://ipinfo.io/country')).Trim() } catch { }
    if (-not $Country) { $Country = 'unknown' }
    Write-Host "exit country (from ipinfo.io): $Country"
    if ($Country -ne 'GB') {
        Write-Host 'WARNING: this is not a UK IP address. Run E4 from the UK (or a UK VPN) for a comparable result.'
    }
    $Check = Join-Path $Out 'recrawl-check'
    if (Test-Path $Check) { Remove-Item -Recurse -Force $Check }
    New-Item -ItemType Directory -Force $Check | Out-Null
    [IO.File]::WriteAllText("$Check\targets.csv", "origin,rank`nhttps://example.com,0`n")
    $argList = @('run', '--frozen', 'python', 'main.py', "`"$Check\targets.csv`"",
        '-n', 1, '-w', 0, '--seed-file', "`"$Out\seed.txt`"",
        '--container-output-dir', "`"$Check\pages`"", '--num-targets', 1, '--no-xvfb')
    $p = Start-Process -FilePath (Get-Command uv).Source -ArgumentList $argList -NoNewWindow -PassThru `
        -RedirectStandardOutput "$Out\recrawl-check.log" -RedirectStandardError "$Out\recrawl-check.err"
    $p.WaitForExit()
    $Page = Get-Item "$Check\pages\example.com.html" -ErrorAction SilentlyContinue
    if (-not $Page -or $Page.Length -eq 0) {
        Write-Host 'ERROR: Chrome could not load https://example.com, so every site of the crawl would fail.'
        Write-Host "Check this machine's Internet access. Last lines of outputs\recrawl-check.log and .err:"
        foreach ($f in "$Out\recrawl-check.log", "$Out\recrawl-check.err") {
            if (Test-Path $f) { Get-Content $f -Tail 20 }
        }
        exit 1
    }
    Write-Host 'Chrome loaded https://example.com'

    Write-Host "==> crawling $N sites with $Workers workers"

    $procs = @()
    for ($w = 0; $w -lt $Workers; $w++) {
        # Start-Process joins the arguments with spaces, so paths are quoted here.
        $argList = @('run', '--frozen', 'python', 'main.py', "`"$Out\gb-named.csv`"",
            '-n', $Workers, '-w', $w, '--seed-file', "`"$Out\seed.txt`"",
            '--container-output-dir', "`"$Out\recrawl`"", '--num-targets', $N, '--no-xvfb')
        $procs += Start-Process -FilePath (Get-Command uv).Source -ArgumentList $argList -NoNewWindow -PassThru `
            -RedirectStandardOutput "$Out\recrawl-worker-$w.log" -RedirectStandardError "$Out\recrawl-worker-$w.err"
    }
    $procs | ForEach-Object { $_.WaitForExit() }
}
finally {
    Pop-Location
}
$Crawled = @(Get-ChildItem "$Out\recrawl" -Filter '*.html' -ErrorAction SilentlyContinue |
    Where-Object { -not $_.Name.StartsWith('_') -and $_.Length -gt 0 }).Count
Write-Host "crawled pages with content: $Crawled of $N"
if ($Crawled -eq 0) {
    Write-Host 'ERROR: the crawl returned no pages. Last lines of outputs\recrawl-worker-0.log and .err:'
    foreach ($f in "$Out\recrawl-worker-0.log", "$Out\recrawl-worker-0.err") {
        if (Test-Path $f) { Get-Content $f -Tail 20 }
    }
    exit 1
}

Push-Location (Join-Path $Root 'analysis')
try {
    Write-Host '==> detectors on the new pages'
    Invoke-Native uv run --frozen python -m prevalence.main --input-dir "$Out\recrawl" --output-dir "$Out\recrawl-json" -n 1 -w 0
    Invoke-Native uv run --frozen python -m prevalence.combine -i "$Out\recrawl-json" -o "$Out\recrawl.csv"

    Write-Host '==> comparison with the released UK crawl'
    Invoke-Native uv run --frozen python -m prevalence.summarize "$Out\recrawl.csv" --compare $Released
}
finally {
    Pop-Location
}

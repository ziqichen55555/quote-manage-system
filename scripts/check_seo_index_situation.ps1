# Public SEO indexability snapshot (no production SSH).
# Usage:
#   .\scripts\check_seo_index_situation.ps1
#   .\scripts\check_seo_index_situation.ps1 -BaseUrl "https://www.reware-project.com" -Label "after-deploy"
param(
    [string]$BaseUrl = "https://www.reware-project.com",
    [string]$Label = ""
)

$ErrorActionPreference = "Stop"
$BaseUrl = $BaseUrl.TrimEnd("/")
$stamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
$labelText = if ($Label) { " ($Label)" } else { "" }

function Get-PageSignals([string]$Html) {
    $title = $null
    if ($Html -match '<title>([^<]+)</title>') { $title = $Matches[1].Trim() }
    $robots = $null
    if ($Html -match '<meta[^>]+name\s*=\s*"robots"[^>]+content\s*=\s*"([^"]*)"') {
        $robots = $Matches[1].Trim()
    }
    $canonical = $null
    if ($Html -match '<link[^>]+rel\s*=\s*"canonical"[^>]+href\s*=\s*"([^"]*)"') {
        $canonical = $Matches[1].Trim()
    }
    [PSCustomObject]@{
        Title     = $title
        Robots    = $robots
        Canonical = $canonical
        NoIndex   = ($Html -match 'name="robots"[^>]+content="[^"]*noindex')
    }
}

Write-Host ""
Write-Host "=== SEO index situation$labelText @ $stamp ===" -ForegroundColor Cyan
Write-Host "Base: $BaseUrl"
Write-Host ""

$fail = 0
$paths = @("/", "/shop", "/home-reware", "/refurbished-computers-perth")

foreach ($path in $paths) {
    $url = "$BaseUrl$path"
    try {
        $resp = Invoke-WebRequest -Uri $url -UseBasicParsing -MaximumRedirection 5 -TimeoutSec 60
        $final = $resp.BaseResponse.ResponseUri.AbsoluteUri
        $sig = Get-PageSignals $resp.Content
        if ($path -eq "/home-reware") {
            $redirected = ($final -eq "$BaseUrl/" -or $final -eq $BaseUrl)
            if ($redirected) {
                Write-Host "[OK] $path -> redirect to $final" -ForegroundColor Green
            } else {
                Write-Host "[WARN] $path -> HTTP $($resp.StatusCode) final=$final (want 301 to /)" -ForegroundColor Yellow
                $fail++
            }
        } elseif ($sig.NoIndex) {
            Write-Host "[FAIL] $path -> HTTP $($resp.StatusCode) robots noindex" -ForegroundColor Red
            $fail++
        } else {
            Write-Host "[OK] $path -> HTTP $($resp.StatusCode) indexable" -ForegroundColor Green
        }
        Write-Host "       title: $($sig.Title)"
        if ($sig.Robots) { Write-Host "       robots: $($sig.Robots)" }
        if ($sig.Canonical) { Write-Host "       canonical: $($sig.Canonical)" }
    } catch {
        Write-Host "[FAIL] $path unreachable: $($_.Exception.Message)" -ForegroundColor Red
        $fail++
    }
}

Write-Host ""
Write-Host "--- robots.txt / sitemap ---" -ForegroundColor Gray
& (Join-Path $PSScriptRoot "daily_seo_check.ps1") -BaseUrl $BaseUrl
$dailyExit = $LASTEXITCODE
if ($dailyExit -ne 0) { $fail++ }

Write-Host ""
if ($fail -gt 0) {
    Write-Host "Overall: $fail issue(s) — homepage noindex blocks Google/Bing on /" -ForegroundColor Red
    exit 1
}
Write-Host "Overall: public index checks passed" -ForegroundColor Green
exit 0
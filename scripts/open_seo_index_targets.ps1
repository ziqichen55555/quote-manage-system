# Open priority URLs for Google/Bing indexing follow-up (browser).
# Does not replace Search Console "Request indexing" — prints the checklist.
param(
    [switch]$OpenBrowser
)

$ErrorActionPreference = "Stop"
$Base = "https://www.reware-project.com"
$urls = @(
    "/",
    "/shop",
    "/shop/category/laptops-6",
    "/refurbished-computers-perth",
    "/second-hand-laptops-perth",
    "/it-asset-disposal-perth",
    "/secure-data-destruction"
)

Write-Host ""
Write-Host "=== Priority SEO URLs (request indexing in GSC + Bing) ===" -ForegroundColor Cyan
foreach ($path in $urls) {
    $full = "$Base$path"
    Write-Host "  $full"
    if ($OpenBrowser) {
        Start-Process $full
        Start-Sleep -Milliseconds 400
    }
}

Write-Host ""
Write-Host "Google Search Console URL inspection:" -ForegroundColor Yellow
Write-Host "  https://search.google.com/search-console"
Write-Host "Bing Webmaster URL submission:" -ForegroundColor Yellow
Write-Host "  https://www.bing.com/webmasters"
Write-Host ""
Write-Host "Target queries to watch in GSC Performance (next 2-4 weeks):"
Write-Host "  Re-Ware Perth | reware-project | second-hand laptops Perth"
Write-Host "  refurbished computers Perth | refurbished laptops Perth"
Write-Host ""

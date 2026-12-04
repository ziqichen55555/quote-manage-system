# Resolve GitHub CLI: PATH, then repo-local portable install (.tools/gh).
$ErrorActionPreference = "Stop"
. (Join-Path $PSScriptRoot "ensure-toolchain-path.ps1")

$cmd = Get-Command gh -ErrorAction SilentlyContinue
if ($cmd) {
    return $cmd.Source
}
$portable = Join-Path (Split-Path $PSScriptRoot -Parent) ".tools\gh\bin\gh.exe"
if (Test-Path $portable) {
    return $portable
}
Write-Host "GitHub CLI (gh) not found. Install: https://cli.github.com/ or run:" -ForegroundColor Yellow
Write-Host "  winget install GitHub.cli" -ForegroundColor Gray
exit 1
# Check -> deploy (optional shell) -> recheck homepage SEO indexability.
#
# Usage (after user confirms deploy in chat):
#   .\scripts\run_seo_index_repair.ps1 -ConfirmDeploy DEPLOY
#   .\scripts\run_seo_index_repair.ps1 -ConfirmDeploy DEPLOY -SkipDeploy   # recheck only
#   .\scripts\run_seo_index_repair.ps1 -ConfirmDeploy DEPLOY -RunProdShellIfNeeded
param(
    [string]$ConfirmDeploy = "",
    [switch]$SkipDeploy,
    [switch]$RunProdShellIfNeeded
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
. (Join-Path $PSScriptRoot "ensure-toolchain-path.ps1")
$Gh = & (Join-Path $PSScriptRoot "resolve-gh.ps1")

function Invoke-PublicCheck([string]$Label) {
    & (Join-Path $PSScriptRoot "check_seo_index_situation.ps1") -Label $Label
    return $LASTEXITCODE
}

Write-Host ""
Write-Host "Step 1: Baseline public check" -ForegroundColor Cyan
$before = Invoke-PublicCheck "before"
Write-Host "Baseline exit code: $before" -ForegroundColor Gray

if (-not $SkipDeploy) {
    if ($ConfirmDeploy -ne "DEPLOY") {
        Write-Host "Pass -ConfirmDeploy DEPLOY to deploy (user must confirm in chat)." -ForegroundColor Yellow
        exit $before
    }
    Write-Host ""
    Write-Host "Step 2: Production deploy" -ForegroundColor Cyan
    & (Join-Path $PSScriptRoot "trigger-prod-deploy.ps1") -ConfirmDeploy DEPLOY
    $deployScriptExit = $LASTEXITCODE
    if ($deployScriptExit -ne 0) {
        exit $deployScriptExit
    }
    $run = & $Gh run list --workflow="Deploy production" --limit 1 --json databaseId,status | ConvertFrom-Json
    if ($run -and $run.databaseId -and $run.status -ne "completed") {
        Write-Host "Waiting for deploy run $($run.databaseId)..."
        & $Gh run watch $run.databaseId --exit-status
        if ($LASTEXITCODE -ne 0) {
            Write-Host "Deploy failed." -ForegroundColor Red
            exit $LASTEXITCODE
        }
    }
    Write-Host "Deploy finished. Pausing 45s for web workers..." -ForegroundColor Gray
    Start-Sleep -Seconds 45
}

Write-Host ""
Write-Host "Step 3: Public recheck" -ForegroundColor Cyan
$after = Invoke-PublicCheck "after"

if ($after -ne 0 -and $RunProdShellIfNeeded) {
    Write-Host ""
    Write-Host "Step 4: Odoo shell repair on production" -ForegroundColor Cyan
    $active = & $Gh run list --limit 15 --json status,name | ConvertFrom-Json | Where-Object {
        $_.status -in @("queued", "in_progress", "pending", "waiting") -and
        $_.name -match "Deploy production|Repair production|Run Odoo shell"
    }
    if ($active) {
        Write-Host "Blocked: production job already running." -ForegroundColor Yellow
        exit $after
    }
    & $Gh workflow run "Run Odoo shell on production" --ref main `
        -f script=fix_seo_homepage_index_shell.py -f confirm_apply=APPLY
    Start-Sleep -Seconds 6
    $shellRun = & $Gh run list --workflow="Run Odoo shell on production" --limit 1 --json databaseId | ConvertFrom-Json
    if ($shellRun.databaseId) {
        & $Gh run watch $shellRun.databaseId --exit-status
    }
    Start-Sleep -Seconds 30
    Write-Host ""
    Write-Host "Step 5: Final public check" -ForegroundColor Cyan
    $after = Invoke-PublicCheck "after-shell"
}

exit $after
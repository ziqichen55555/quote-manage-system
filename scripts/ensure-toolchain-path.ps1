# Ensure git (and gh deps) are on PATH for this PowerShell session.
# gh needs git to resolve the repository root.
$ErrorActionPreference = "Stop"

if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    $prepend = @()
    foreach ($d in @(
        "$env:ProgramFiles\Git\cmd",
        "$env:ProgramFiles\Git\bin",
        ${env:ProgramFiles(x86)} + "\Git\cmd"
    )) {
        if ($d -and (Test-Path (Join-Path $d "git.exe"))) {
            $prepend += $d
        }
    }
    if ($prepend.Count -gt 0) {
        $env:Path = ($prepend -join ";") + ";" + $env:Path
    }
}

if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    Write-Host "ERROR: git not found. Install Git for Windows: https://git-scm.com/download/win" -ForegroundColor Red
    exit 1
}
<#
.SYNOPSIS
  One-click builder and Clean-PC isolation verifier for dist\SudokuVisualizer.exe.
#>
param(
    [string]$CondaEnvName = "sudoku"
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectRoot

# Locate Python inside the 'sudoku' Conda environment
$Candidates = @(
    "$env:CONDA_PREFIX\python.exe",
    "$env:USERPROFILE\anaconda3\envs\$CondaEnvName\python.exe",
    "$env:USERPROFILE\miniconda3\envs\$CondaEnvName\python.exe",
    "C:\ProgramData\Anaconda3\envs\$CondaEnvName\python.exe"
)
$PythonExe = $null
foreach ($c in $Candidates) {
    if ($c -and (Test-Path $c) -and ($c -like "*\$CondaEnvName\python.exe")) {
        $PythonExe = $c
        break
    }
}
if (-not $PythonExe) {
    throw "Could not locate Python executable for Conda environment '$CondaEnvName'."
}
$EnvRoot = Split-Path -Parent $PythonExe
$CondaLibBin = Join-Path $EnvRoot "Library\bin"

Write-Host "==> [1/4] Running automated pytest suite..." -ForegroundColor Cyan
$env:QT_QPA_PLATFORM = "offscreen"
& $PythonExe -m pytest -q
if ($LASTEXITCODE -ne 0) { throw "Pre-build pytest suite failed." }
Remove-Item Env:\QT_QPA_PLATFORM -ErrorAction SilentlyContinue

Write-Host "==> [2/4] Generating multi-resolution Sudoku .ico asset..." -ForegroundColor Cyan
& $PythonExe "$ProjectRoot\scripts\generate_icon.py"
if ($LASTEXITCODE -ne 0) { throw "Icon generation failed." }

Write-Host "==> [3/4] Packaging standalone single-file SudokuVisualizer.exe via PyInstaller..." -ForegroundColor Cyan
$OriginalPath = $env:PATH
try {
    $env:PATH = "$CondaLibBin;$EnvRoot;$EnvRoot\Scripts;$OriginalPath"
    & $PythonExe -m PyInstaller --noconfirm --clean "$ProjectRoot\SudokuVisualizer.spec"
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed." }
} finally {
    $env:PATH = $OriginalPath
}

$BuiltExe = Join-Path $ProjectRoot "dist\SudokuVisualizer.exe"
if (-not (Test-Path $BuiltExe)) {
    throw "Expected output executable not found at $BuiltExe"
}

Write-Host "==> [4/4] Verifying standalone .exe in isolated Clean-PATH (zero Python/Conda)..." -ForegroundColor Cyan
$VerifyDir = Join-Path $env:TEMP ("sudoku_exe_verify_" + [Guid]::NewGuid().ToString("N").Substring(0, 8))
New-Item -ItemType Directory -Path $VerifyDir -Force | Out-Null
try {
    $IsolatedExe = Join-Path $VerifyDir "SudokuVisualizer.exe"
    $ResultTxt = Join-Path $VerifyDir "selftest_result.txt"
    Copy-Item $BuiltExe $IsolatedExe -Force

    $SavedPath = $env:PATH
    $SavedPyHome = $env:PYTHONHOME
    $SavedPyPath = $env:PYTHONPATH
    $SavedConda = $env:CONDA_PREFIX
    try {
        # Strip PATH down exclusively to base Windows OS directories
        $env:PATH = "$env:SystemRoot\System32;$env:SystemRoot;$env:SystemRoot\System32\Wbem"
        Remove-Item Env:\PYTHONHOME -ErrorAction SilentlyContinue
        Remove-Item Env:\PYTHONPATH -ErrorAction SilentlyContinue
        Remove-Item Env:\CONDA_PREFIX -ErrorAction SilentlyContinue

        $proc = Start-Process -FilePath $IsolatedExe -ArgumentList @("--self-test", "--self-test-out", $ResultTxt) -Wait -PassThru
        if ($proc.ExitCode -ne 0) {
            $errBody = if (Test-Path $ResultTxt) { Get-Content $ResultTxt -Raw } else { "No output file produced" }
            throw "Isolated self-test failed with exit code $($proc.ExitCode): $errBody"
        }
        $verdict = (Get-Content $ResultTxt -Raw).Trim()
        if (-not $verdict.StartsWith("PASS")) {
            throw "Unexpected self-test output: $verdict"
        }
        Write-Host "    Isolated Clean-PC Self-Test: $verdict" -ForegroundColor Green
    } finally {
        $env:PATH = $SavedPath
        if ($SavedPyHome) { $env:PYTHONHOME = $SavedPyHome }
        if ($SavedPyPath) { $env:PYTHONPATH = $SavedPyPath }
        if ($SavedConda) { $env:CONDA_PREFIX = $SavedConda }
    }
} finally {
    Remove-Item $VerifyDir -Recurse -Force -ErrorAction SilentlyContinue
}

$FileInfo = Get-Item $BuiltExe
$SizeMB = [Math]::Round($FileInfo.Length / 1MB, 2)
$Hash = (Get-FileHash $BuiltExe -Algorithm SHA256).Hash

Write-Host ""
Write-Host "============================================================" -ForegroundColor Green
Write-Host " Standalone Build Succeeded!" -ForegroundColor Green
Write-Host " Executable : $BuiltExe"
Write-Host " File Size  : $SizeMB MB"
Write-Host " SHA-256    : $Hash"
Write-Host "============================================================" -ForegroundColor Green

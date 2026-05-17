param(
    [string]$Python = "python"
)

$ErrorActionPreference = "Stop"

$repoRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
$venvDir = Join-Path $repoRoot ".venv"
$venvPython = Join-Path $venvDir "Scripts\python.exe"

Write-Host "Repository: $repoRoot"

if (-not (Test-Path $venvPython)) {
    Write-Host "Creating virtual environment at $venvDir"
    & $Python -m venv $venvDir
}
else {
    Write-Host "Virtual environment already exists."
}

Write-Host "Installing project and dev dependencies..."
& $venvPython -m pip install --upgrade pip
& $venvPython -m pip install -e ".[dev]"

Write-Host ""
Write-Host "Setup complete."
Write-Host "Activate with:"
Write-Host "  .\.venv\Scripts\Activate.ps1"

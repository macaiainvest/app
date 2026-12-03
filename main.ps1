. (Join-Path $PSScriptRoot "scripts\ensure_venv.ps1")
$venvPython = Get-MacaiaPython -ProjectRoot $PSScriptRoot

if (-not $venvPython) {
    exit 1
}

& $venvPython (Join-Path $PSScriptRoot "main.py")
exit $LASTEXITCODE
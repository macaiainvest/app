if ([System.Environment]::OSVersion.Platform.ToString() -ne "Win32NT") {
    $platform = [System.Runtime.InteropServices.RuntimeInformation]::OSDescription
    if ($platform -match "Linux") {
        & python3 (Join-Path $PSScriptRoot "scripts\build_linux.py")
        exit $LASTEXITCODE
    }
    if ($platform -match "Darwin|Mac") {
        & python3 (Join-Path $PSScriptRoot "scripts\build_macos.py")
        exit $LASTEXITCODE
    }
    Write-Error "Sistema operativo non supportato dalla build automatica."
    exit 1
}

. (Join-Path $PSScriptRoot "scripts\ensure_venv.ps1")
$venvPython = Get-MacaiaPython -ProjectRoot $PSScriptRoot

if (-not $venvPython) {
    exit 1
}

function Install-BuildRequirements {
    param([switch]$Repair)

    $installArguments = @("-m", "pip", "install", "--only-binary=:all:")
    if ($Repair) {
        $installArguments += @("--force-reinstall", "--no-cache-dir")
    }
    $installArguments += @(
        "-r", (Join-Path $PSScriptRoot "requirements.txt"),
        "-r", (Join-Path $PSScriptRoot "requirements-build.txt")
    )

    & $venvPython @installArguments | Out-Host
    return $LASTEXITCODE
}

$installResult = Install-BuildRequirements
if ($installResult -ne 0) {
    Write-Warning "Installazione incompleta; avvio il ripristino automatico delle dipendenze."
    $installResult = Install-BuildRequirements -Repair
}
if ($installResult -ne 0) {
    Write-Error "Dipendenze non installabili. Controlla la rete e i log di pip; build interrotta."
    exit $installResult
}

& $venvPython -m pip check
$checkResult = $LASTEXITCODE
& $venvPython (Join-Path $PSScriptRoot "scripts\verify_build_dependencies.py")
$verifyResult = $LASTEXITCODE

if (($checkResult -ne 0) -or ($verifyResult -ne 0)) {
    Write-Warning "Rilevate dipendenze mancanti o danneggiate; ripristino automatico in corso."
    $installResult = Install-BuildRequirements -Repair
    if ($installResult -ne 0) {
        Write-Error "Ripristino delle dipendenze non riuscito; build interrotta."
        exit $installResult
    }

    & $venvPython -m pip check
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Le dipendenze restano incompatibili dopo il ripristino; build interrotta."
        exit $LASTEXITCODE
    }

    & $venvPython (Join-Path $PSScriptRoot "scripts\verify_build_dependencies.py")
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Una o più dipendenze sono ancora mancanti o danneggiate; build interrotta."
        exit $LASTEXITCODE
    }
}

& $venvPython (Join-Path $PSScriptRoot "scripts\build_exe.py")
if ($LASTEXITCODE -eq 0) {
    Write-Host "Executable disponibile: $(Join-Path $PSScriptRoot 'download\MacaiaInvest.exe')"
}
exit $LASTEXITCODE
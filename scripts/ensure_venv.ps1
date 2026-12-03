function Get-MacaiaPython {
    param(
        [Parameter(Mandatory = $true)]
        [string]$ProjectRoot
    )

    $venvDirectory = Join-Path $ProjectRoot ".venv"
    $venvPython = Join-Path $venvDirectory "Scripts\python.exe"
    $recreate = -not (Test-Path $venvPython)

    if (-not $recreate) {
        $version = & $venvPython -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"
        $recreate = ($LASTEXITCODE -ne 0) -or ($version.Trim() -ne "3.12")
    }

    if (-not $recreate) {
        & $venvPython -m pip --version *> $null
        $recreate = $LASTEXITCODE -ne 0
    }

    if ($recreate) {
        if (-not (Get-Command py -ErrorAction SilentlyContinue)) {
            Write-Error "Python 3.12 non trovato. Installalo prima di avviare MacaiaInvest."
            return $null
        }

        Write-Host "Creazione o ripristino dell'ambiente virtuale Python 3.12..."
        & py -3.12 -m venv --clear $venvDirectory
        if ($LASTEXITCODE -ne 0) {
            Write-Error "Impossibile creare l'ambiente virtuale Python 3.12."
            return $null
        }
    }

    & $venvPython -m pip --version *> $null
    if ($LASTEXITCODE -ne 0) {
        Write-Error "pip non è disponibile nell'ambiente virtuale appena creato."
        return $null
    }

    return $venvPython
}

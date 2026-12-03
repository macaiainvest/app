$ErrorActionPreference = "Stop"

$expectedRemote = "https://github.com/macaiainvest/MacaiaInvest-app.git"
$actualRemote = & git remote get-url origin
if ($LASTEXITCODE -ne 0) {
    throw "Unable to read the origin remote."
}
if ($actualRemote.TrimEnd("/") -ne $expectedRemote) {
    throw "The origin remote must point to '$expectedRemote'."
}

& git push --set-upstream origin main
if ($LASTEXITCODE -ne 0) {
    throw "Failed to push main to origin."
}
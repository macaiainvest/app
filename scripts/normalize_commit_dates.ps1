<#
.SYNOPSIS
Sets author and committer dates for a branch's full history, then updates its remote.

.DESCRIPTION
Rewrites commit IDs and force-pushes with a lease. The original history is preserved
in a local backup branch. A modified built executable is stashed and restored; other
working-tree changes stop the script.

.EXAMPLE
.\normalize_commit_dates.ps1

.EXAMPLE
.\normalize_commit_dates.ps1 -FixedDate "2001-01-01T00:00:00Z"
#>
[CmdletBinding(SupportsShouldProcess = $true)]
param(
    [string]$Remote = "origin",
    [string]$Branch = "main",
    [string]$FixedDate = "2000-01-01T00:00:00Z",
    [switch]$SkipPush
)

$ErrorActionPreference = "Stop"

$repoRootOutput = & git -C $PSScriptRoot rev-parse --show-toplevel 2>&1
if ($LASTEXITCODE -ne 0) {
    throw "Unable to locate the Git repository from '$PSScriptRoot'."
}
$repoRoot = ($repoRootOutput | Out-String).Trim()

function Invoke-Git {
    param([Parameter(Mandatory = $true)][string[]]$GitArgs)

    $previousErrorActionPreference = $ErrorActionPreference
    try {
        $ErrorActionPreference = "Continue"
        $rawOutput = & git -C $repoRoot @GitArgs 2>&1
        $exitCode = $LASTEXITCODE
        $output = ($rawOutput | Out-String).Trim()
    }
    finally {
        $ErrorActionPreference = $previousErrorActionPreference
    }

    if ($exitCode -ne 0) {
        throw "Git command failed: git $($GitArgs -join ' ')`n$output"
    }
    return $output
}

$null = Invoke-Git -GitArgs @("check-ref-format", "--branch", $Branch)
$currentBranch = Invoke-Git -GitArgs @("rev-parse", "--abbrev-ref", "HEAD")
if ($currentBranch -ne $Branch) {
    throw "Switch to '$Branch' before running this script (current branch: '$currentBranch')."
}

$workingTree = & git -C $repoRoot status --porcelain --untracked-files=all 2>&1
if ($LASTEXITCODE -ne 0) {
    throw "Unable to inspect the Git working tree: $($workingTree -join ' ')"
}
$scriptPath = (Resolve-Path $MyInvocation.MyCommand.Path).Path
$scriptRelativePath = $scriptPath.Substring($repoRoot.Length).TrimStart([char[]]@('\', '/')).Replace('\', '/')
$executableRelativePath = "download/MacaiaInvest.exe"
$dirtyPaths = @(
    $workingTree |
        Where-Object { $_ } |
        ForEach-Object {
            $entry = [string]$_
            if ($entry.Length -lt 4) {
                return $entry
            }
            $entry.Substring(3).Replace('\', '/')
        }
)
$executableIsDirty = $dirtyPaths -contains $executableRelativePath
$unexpectedChanges = @(
    $dirtyPaths |
        Where-Object {
            $_ -ne $scriptRelativePath -and
            $_ -ne ".vscode/settings.json" -and
            -not ($executableIsDirty -and $_ -eq $executableRelativePath)
        }
)
if ($unexpectedChanges.Count -gt 0) {
    throw "Working tree has changes other than this script and the built executable. Commit or stash them before rewriting history: $($unexpectedChanges -join '; ')"
}
if ($workingTree) {
    Write-Host "Ignoring this script file in the clean-tree check."
}
$executableHashBefore = $null
if ($executableIsDirty) {
    Write-Host "The built executable will be stashed temporarily and restored after the operation."
    $executableHashBefore = (Get-FileHash -LiteralPath (Join-Path $repoRoot $executableRelativePath) -Algorithm SHA256).Hash
}

try {
    $parsedDate = [DateTimeOffset]::Parse(
        $FixedDate,
        [System.Globalization.CultureInfo]::InvariantCulture
    ).ToUniversalTime()
}
catch {
    throw "Invalid fixed date '$FixedDate'. Use an ISO-8601 date, for example 2000-01-01T00:00:00Z."
}
$normalizedDate = $parsedDate.ToString("yyyy-MM-dd'T'HH:mm:ss'Z'")

$remoteRef = "refs/remotes/$Remote/$Branch"
$remoteBranch = Invoke-Git -GitArgs @("ls-remote", "--heads", $Remote, "refs/heads/$Branch")
$remoteHead = $null
if ($remoteBranch) {
    $null = Invoke-Git -GitArgs @(
        "fetch",
        "--no-tags",
        $Remote,
        "+refs/heads/${Branch}:$remoteRef"
    )
    $remoteHead = Invoke-Git -GitArgs @("rev-parse", $remoteRef)
}
if ($SkipPush -and $remoteHead) {
    throw "-SkipPush can only be used when '$Remote/$Branch' does not exist yet."
}
$localHead = Invoke-Git -GitArgs @("rev-parse", "HEAD")
$alreadyRewritten = $false
if ($remoteHead -and $localHead -ne $remoteHead) {
    $localTree = Invoke-Git -GitArgs @("rev-parse", "$Branch^{tree}")
    $remoteTree = Invoke-Git -GitArgs @("rev-parse", "$remoteRef^{tree}")
    $localParent = Invoke-Git -GitArgs @("rev-parse", "$Branch^")
    $remoteParent = Invoke-Git -GitArgs @("rev-parse", "$remoteRef^")
    $localAuthor = Invoke-Git -GitArgs @("show", "-s", "--format=%an <%ae>", $Branch)
    $remoteAuthor = Invoke-Git -GitArgs @("show", "-s", "--format=%an <%ae>", $remoteRef)
    $localCommitter = Invoke-Git -GitArgs @("show", "-s", "--format=%cn <%ce>", $Branch)
    $remoteCommitter = Invoke-Git -GitArgs @("show", "-s", "--format=%cn <%ce>", $remoteRef)
    $localMessage = Invoke-Git -GitArgs @("show", "-s", "--format=%B", $Branch)
    $remoteMessage = Invoke-Git -GitArgs @("show", "-s", "--format=%B", $remoteRef)
    $localAuthorDate = Invoke-Git -GitArgs @("show", "-s", "--format=%aI", $Branch)
    $localCommitterDate = Invoke-Git -GitArgs @("show", "-s", "--format=%cI", $Branch)

    $alreadyRewritten = (
        $localTree -eq $remoteTree -and
        $localParent -eq $remoteParent -and
        $localAuthor -eq $remoteAuthor -and
        $localCommitter -eq $remoteCommitter -and
        $localMessage -eq $remoteMessage -and
        $localAuthorDate -eq $normalizedDate -and
        $localCommitterDate -eq $normalizedDate
    )
    if (-not $alreadyRewritten) {
        throw "Local '$Branch' differs from '$Remote/$Branch' beyond an interrupted date rewrite. No push was made."
    }
    Write-Host "Found a matching local date rewrite; validating it before resuming the push."
}

$timestamp = Get-Date -Format "yyyyMMdd-HHmmss"
$backupBranch = "backup/date-normalization/$timestamp"
$envFilter = "GIT_AUTHOR_DATE='$normalizedDate'; export GIT_AUTHOR_DATE; GIT_COMMITTER_DATE='$normalizedDate'; export GIT_COMMITTER_DATE"
$operation = if ($SkipPush) {
    "Rewrite all commit dates locally"
}
else {
    "Rewrite all commit dates and push"
}

if ($PSCmdlet.ShouldProcess("$Remote/$Branch", "$operation to $normalizedDate")) {
    $stashCreated = $false
    try {
        if ($executableIsDirty) {
            $stashBefore = Invoke-Git -GitArgs @("stash", "list", "-1", "--format=%H")
            $null = Invoke-Git -GitArgs @(
                "stash",
                "push",
                "-m",
                "temporary preservation for commit-date rewrite",
                "--",
                $executableRelativePath
            )
            $stashAfter = Invoke-Git -GitArgs @("stash", "list", "-1", "--format=%H")
            if (-not $stashAfter -or $stashAfter -eq $stashBefore) {
                throw "Unable to preserve the modified executable in a temporary stash."
            }
            $stashCreated = $true
        }

        if (-not $alreadyRewritten) {
            $null = Invoke-Git -GitArgs @("branch", $backupBranch, $localHead)

            $null = Invoke-Git -GitArgs @(
                "filter-branch",
                "--force",
                "--env-filter",
                $envFilter,
                $Branch
            )
        }

        $newHead = Invoke-Git -GitArgs @("rev-parse", $Branch)
        $authorDates = (Invoke-Git -GitArgs @("log", "--format=%aI", $Branch)) -split '\r?\n'
        $committerDates = (Invoke-Git -GitArgs @("log", "--format=%cI", $Branch)) -split '\r?\n'
        $unexpectedAuthorDates = @($authorDates | Where-Object { $_ -and $_ -ne $normalizedDate })
        $unexpectedCommitterDates = @($committerDates | Where-Object { $_ -and $_ -ne $normalizedDate })
        if ($unexpectedAuthorDates.Count -gt 0 -or $unexpectedCommitterDates.Count -gt 0) {
            throw "Not every commit has the requested author and committer dates; refusing to push."
        }

        if ($SkipPush) {
            Write-Host "Rewrote '$Branch' locally; no remote push was made."
        }
        else {
            $lease = "--force-with-lease=refs/heads/${Branch}:$remoteHead"
            $refspec = "refs/heads/${Branch}:refs/heads/${Branch}"
            $null = Invoke-Git -GitArgs @("push", $lease, $Remote, $refspec)

            $null = Invoke-Git -GitArgs @("fetch", "--no-tags", $Remote, "+refs/heads/${Branch}:$remoteRef")
            $pushedHead = Invoke-Git -GitArgs @("rev-parse", $remoteRef)
            if ($pushedHead -ne $newHead) {
                throw "Push completed, but the remote branch does not match the rewritten local branch."
            }

            Write-Host "Updated $Remote/$Branch with commit dates set to $normalizedDate."
        }

        if (-not $alreadyRewritten) {
            Write-Host "Original history preserved locally at branch '$backupBranch'."
        }
    }
    finally {
        if ($stashCreated) {
            $null = Invoke-Git -GitArgs @("stash", "pop")
            $executableHashAfter = (Get-FileHash -LiteralPath (Join-Path $repoRoot $executableRelativePath) -Algorithm SHA256).Hash
            if ($executableHashAfter -ne $executableHashBefore) {
                throw "The executable was restored, but its SHA256 changed."
            }
        }
    }
}

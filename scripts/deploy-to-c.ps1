<#
.SYNOPSIS
    Deploys the runtime files of IdleAlert to C:\progs\IdleAlert so pre-VeraCrypt boot alerts work without L:\.
#>
[CmdletBinding()]
param(
    [string]$Destination = "C:\progs\IdleAlert"
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot

New-Item -ItemType Directory -Path $Destination -Force | Out-Null
New-Item -ItemType Directory -Path (Join-Path $Destination "idle_alert") -Force | Out-Null

Copy-Item -LiteralPath (Join-Path $RepoRoot "run.pyw") -Destination (Join-Path $Destination "run.pyw") -Force

$srcPkg = Join-Path $RepoRoot "idle_alert"
$dstPkg = Join-Path $Destination "idle_alert"
& robocopy $srcPkg $dstPkg /MIR /XD "__pycache__" /NFL /NDL /NJH /NJS /NP | Out-Null
if ($LASTEXITCODE -ge 8) {
    throw "robocopy failed with exit code $LASTEXITCODE"
}

Write-Host "Deployed IdleAlert runtime to $Destination"

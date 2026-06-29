param(
    [switch]$Quiet
)

$ErrorActionPreference = "Stop"

$scriptPath = $PSCommandPath
if (-not $scriptPath) {
    $scriptPath = $MyInvocation.MyCommand.Path
}

$scriptDir = Split-Path -Parent $scriptPath
$projectRoot = Split-Path -Parent $scriptDir
$nodeDir = Join-Path $projectRoot ".tools\node-v20.20.2-win-x64"
$nodeExe = Join-Path $nodeDir "node.exe"
$npmCmd = Join-Path $nodeDir "npm.cmd"

if (-not (Test-Path -LiteralPath $nodeExe)) {
    throw "Local Node.js runtime not found: $nodeExe"
}

if (-not (Test-Path -LiteralPath $npmCmd)) {
    throw "Local npm command not found: $npmCmd"
}

$pathParts = $env:Path -split ";" | Where-Object { $_ -and $_.Trim().Length -gt 0 }
$normalizedNodeDir = [System.IO.Path]::GetFullPath($nodeDir).TrimEnd("\")
$alreadyPresent = $false
foreach ($part in $pathParts) {
    try {
        if ([System.IO.Path]::GetFullPath($part).TrimEnd("\") -ieq $normalizedNodeDir) {
            $alreadyPresent = $true
            break
        }
    } catch {
        continue
    }
}

if (-not $alreadyPresent) {
    $env:Path = "$nodeDir;$env:Path"
}

$env:MISSION_CONTROL_LOCAL_NODE_DIR = $nodeDir

if (-not $Quiet) {
    $nodeVersion = & $nodeExe --version
    $npmVersion = & $npmCmd --version
    Write-Host "Local Node enabled for this PowerShell session."
    Write-Host "  node: $nodeExe ($nodeVersion)"
    Write-Host "  npm:  $npmCmd ($npmVersion)"
}

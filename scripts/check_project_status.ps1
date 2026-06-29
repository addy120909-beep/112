param(
    [switch]$SkipEncodingScan
)

$ErrorActionPreference = "Stop"

. "$PSScriptRoot\use_utf8_console.ps1"

$root = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location $root

Write-Host ""
Write-Host "Project root: $root"

$requiredMemoryFiles = @(
    "CONSTITUTION.md",
    "project_memory\README.md",
    "project_memory\CURRENT_STATUS.md",
    "project_memory\NEXT_TASK.md",
    "project_memory\DECISIONS.md",
    "project_memory\RULES.md",
    "project_memory\CHANGELOG.md",
    "project_memory\HANDOFF.md",
    "HANDOFF.md"
)

Write-Host ""
Write-Host "Project Memory:"
foreach ($file in $requiredMemoryFiles) {
    if (Test-Path $file) {
        Write-Host "  OK   $file"
    } else {
        Write-Host "  MISS $file"
    }
}

Write-Host ""
Write-Host "Constitution self-check:"
if (Test-Path "CONSTITUTION.md") {
    Write-Host "  OK   CONSTITUTION.md exists and must be read before development."
    Write-Host "  NOTE Stop if the requested work conflicts with Mission Control, Agent boundaries, explainability, or live-trading protection."
} else {
    Write-Host "  MISS CONSTITUTION.md is missing. Stop development."
}

Write-Host ""
Write-Host "Git:"
$git = Get-Command git -ErrorAction SilentlyContinue
if ($git) {
    Write-Host "  OK   $($git.Source)"
    git status --short
} else {
    Write-Host "  MISS git is not available on PATH in this shell."
    Write-Host "       Install Git for Windows or add git.exe to PATH before using git commands."
}

if (-not $SkipEncodingScan) {
    Write-Host ""
    Write-Host "Encoding scan:"
    $targets = @(
        "CHANGELOG.md",
        "HANDOFF.md",
        "project_memory",
        "src\trading_system\dashboard",
        "src\trading_system\desktop",
        "src\trading_system\mission_control",
        "scripts\run_dashboard_backend.py",
        "scripts\run_mission_control.py"
    )
    $pattern = "锟|绛|鏃|锛|鍚|寮|涓|闂|勫|粨|暐|涔|殑|傜|€|乄|丄|丱|丆|乣|歚|孧|圓|圤|乀|乂|丩|宍|沀"
    $rg = Get-Command rg -ErrorAction SilentlyContinue
    if ($rg) {
        $matches = & rg -n $pattern @targets
        if ($LASTEXITCODE -eq 0) {
            Write-Host "  WARN possible mojibake found:"
            $matches
        } else {
            Write-Host "  OK   no common mojibake markers found in target files."
        }
    } else {
        $files = foreach ($target in $targets) {
            if (Test-Path $target -PathType Container) {
                Get-ChildItem $target -Recurse -File -Include *.py,*.md,*.ps1
            } elseif (Test-Path $target -PathType Leaf) {
                Get-Item $target
            }
        }
        $matches = Select-String -Path $files.FullName -Pattern $pattern -Encoding UTF8 -ErrorAction SilentlyContinue
        if ($matches) {
            Write-Host "  WARN possible mojibake found:"
            $matches | ForEach-Object { "{0}:{1}:{2}" -f $_.Path, $_.LineNumber, $_.Line.Trim() }
        } else {
            Write-Host "  OK   no common mojibake markers found in target files."
        }
    }
}

Write-Host ""
Write-Host "Done."

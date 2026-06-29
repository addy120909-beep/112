param(
    [int]$StartupTimeoutSeconds = 20,
    [int]$RunSeconds = 5,
    [string]$ReportDir = "reports\smoke"
)

$ErrorActionPreference = "Stop"

$scriptPath = $PSCommandPath
if (-not $scriptPath) {
    $scriptPath = $MyInvocation.MyCommand.Path
}

$scriptDir = Split-Path -Parent $scriptPath
$projectRoot = Split-Path -Parent $scriptDir
Set-Location -LiteralPath $projectRoot

. (Join-Path $scriptDir "use_local_node.ps1") -Quiet

function New-SmokeResult {
    param(
        [string]$Name,
        [string]$Status = "PENDING"
    )

    [ordered]@{
        name = $Name
        status = $Status
        command = $null
        port = $null
        root_pid = $null
        started_pids = @()
        started_at = $null
        ended_at = $null
        stdout_log = $null
        stderr_log = $null
        evidence = @()
        errors = @()
    }
}

function Test-PortFree {
    param([int]$Port)

    $listener = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
    return $null -eq $listener
}

function Get-FreeTcpPort {
    param(
        [int]$Minimum = 18000,
        [int]$Maximum = 24000
    )

    for ($attempt = 0; $attempt -lt 120; $attempt++) {
        $port = Get-Random -Minimum $Minimum -Maximum $Maximum
        if (Test-PortFree -Port $port) {
            return $port
        }
    }

    throw "Could not find a free TCP port in range $Minimum-$Maximum"
}

function Get-ProcessCommandLine {
    param([int]$ProcessId)

    $process = Get-CimInstance Win32_Process -Filter "ProcessId=$ProcessId" -ErrorAction SilentlyContinue
    if ($process) {
        return [string]$process.CommandLine
    }
    return ""
}

function Get-ChildProcessIds {
    param([int]$ParentProcessId)

    @(Get-CimInstance Win32_Process -Filter "ParentProcessId=$ParentProcessId" -ErrorAction SilentlyContinue | ForEach-Object { [int]$_.ProcessId })
}

function Get-ProcessTreeIds {
    param([int]$RootPid)

    $seen = New-Object "System.Collections.Generic.HashSet[int]"
    $queue = New-Object "System.Collections.Generic.Queue[int]"
    [void]$queue.Enqueue($RootPid)

    while ($queue.Count -gt 0) {
        $processId = $queue.Dequeue()
        if (-not $seen.Add($processId)) {
            continue
        }
        foreach ($child in Get-ChildProcessIds -ParentProcessId $processId) {
            if (-not $seen.Contains($child)) {
                [void]$queue.Enqueue($child)
            }
        }
    }

    @($seen)
}

function Test-OwnedCommandLine {
    param(
        [int]$ProcessId,
        [string]$ExpectedToken
    )

    $commandLine = Get-ProcessCommandLine -ProcessId $ProcessId
    if (-not $commandLine) {
        return $false
    }

    $projectMatch = $commandLine -like "*$projectRoot*" -or $commandLine -like "*ai%E8%BD%AF%E4%BB%B6*" -or $commandLine -like "*量化研究*"
    $tokenMatch = $commandLine -like "*$ExpectedToken*"
    return $projectMatch -and $tokenMatch
}

function Test-OwnedDevCommandLine {
    param(
        [int]$ProcessId,
        [string]$ExpectedToken
    )

    $commandLine = Get-ProcessCommandLine -ProcessId $ProcessId
    if (-not $commandLine) {
        return $false
    }

    $nodeDir = [string]$env:MISSION_CONTROL_LOCAL_NODE_DIR
    $projectMatch = $commandLine.IndexOf($projectRoot, [System.StringComparison]::OrdinalIgnoreCase) -ge 0
    $nodeMatch = $nodeDir -and $commandLine.IndexOf($nodeDir, [System.StringComparison]::OrdinalIgnoreCase) -ge 0
    $encodedPathMatch = $commandLine -like "*ai%E8%BD%AF%E4%BB%B6*"
    $ownedPathMatch = $projectMatch -or $nodeMatch -or $encodedPathMatch

    $workspaceTokenMatch = $ExpectedToken -and $commandLine.IndexOf($ExpectedToken, [System.StringComparison]::OrdinalIgnoreCase) -ge 0
    $toolTokenMatch = $commandLine -match "(?i)(npm\.cmd|npm-cli\.js|node\.exe|node_modules|tsx|vite)"

    return $ownedPathMatch -and ($workspaceTokenMatch -or $toolTokenMatch)
}

function Get-ProjectNodeProcessIds {
    $processes = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue |
        Where-Object {
            $_.Name -match "^(node|npm)" -and
            $_.CommandLine -and
            ($_.CommandLine.IndexOf($projectRoot, [System.StringComparison]::OrdinalIgnoreCase) -ge 0 -or $_.CommandLine -like "*ai%E8%BD%AF%E4%BB%B6*")
        }

    @($processes | ForEach-Object { [int]$_.ProcessId })
}

function Stop-OwnedProcessTree {
    param(
        [int]$RootPid,
        [string]$ExpectedToken,
        [ref]$Result
    )

    $treeIds = @(Get-ProcessTreeIds -RootPid $RootPid | Sort-Object -Descending)
    $Result.Value.started_pids = @($treeIds)

    foreach ($processId in $treeIds) {
        $exists = Get-Process -Id $processId -ErrorAction SilentlyContinue
        if (-not $exists) {
            continue
        }

        if (-not (Test-OwnedDevCommandLine -ProcessId $processId -ExpectedToken $ExpectedToken)) {
            $Result.Value.evidence += "Skipped cleanup for PID $processId because command line did not match expected project token."
            continue
        }

        try {
            Stop-Process -Id $processId -Force -ErrorAction Stop
            $Result.Value.evidence += "Stopped owned PID $processId."
        } catch {
            $Result.Value.errors += "Failed to stop PID ${processId}: $($_.Exception.Message)"
        }
    }
}

function Wait-HttpOk {
    param(
        [string]$Url,
        [int]$TimeoutSeconds
    )

    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    $lastError = $null
    while ((Get-Date) -lt $deadline) {
        try {
            $response = Invoke-WebRequest -Uri $Url -TimeoutSec 3
            if ($response.StatusCode -ge 200 -and $response.StatusCode -lt 300) {
                return $response
            }
            $lastError = "HTTP $($response.StatusCode)"
        } catch {
            $lastError = $_.Exception.Message
        }
        Start-Sleep -Milliseconds 500
    }

    throw "Timed out waiting for $Url. Last error: $lastError"
}

function Start-SmokeProcess {
    param(
        [string]$Name,
        [string[]]$Arguments,
        [hashtable]$Environment = @{},
        [string]$ExpectedToken,
        [string]$ReportRoot
    )

    $result = New-SmokeResult -Name $Name
    $result.command = "npm $($Arguments -join ' ')"
    $result.started_at = (Get-Date).ToString("s")
    $result.stdout_log = Join-Path $ReportRoot "$Name.stdout.log"
    $result.stderr_log = Join-Path $ReportRoot "$Name.stderr.log"

    foreach ($key in $Environment.Keys) {
        [Environment]::SetEnvironmentVariable($key, [string]$Environment[$key], "Process")
    }

    $process = Start-Process -FilePath "npm.cmd" -ArgumentList $Arguments -WorkingDirectory $projectRoot -PassThru -WindowStyle Hidden -RedirectStandardOutput $result.stdout_log -RedirectStandardError $result.stderr_log
    $result.root_pid = $process.Id
    $result.evidence += "Started root PID $($process.Id)."

    return [ordered]@{
        process = $process
        result = $result
        expected_token = $ExpectedToken
    }
}

function Get-LogTail {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path)) {
        return @()
    }
    @(Get-Content -LiteralPath $Path -Tail 20 -ErrorAction SilentlyContinue | ForEach-Object { [string]$_ })
}

$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$reportRoot = Join-Path (Resolve-Path ".").Path (Join-Path $ReportDir "v4-smoke-$stamp")
New-Item -ItemType Directory -Force -Path $reportRoot | Out-Null

$gatewayPort = Get-FreeTcpPort
$frontendPort = Get-FreeTcpPort
while ($frontendPort -eq $gatewayPort) {
    $frontendPort = Get-FreeTcpPort
}

$report = [ordered]@{
    created_at = (Get-Date).ToString("s")
    project_root = $projectRoot
    local_node_dir = $env:MISSION_CONTROL_LOCAL_NODE_DIR
    gateway_port = $gatewayPort
    frontend_port = $frontendPort
    pre_existing_project_node_pids = @(Get-ProjectNodeProcessIds)
    post_cleanup_new_project_node_pids = @()
    results = @()
    summary = "PENDING"
}

$gateway = $null
$backend = $null
$frontend = $null

try {
    $gateway = Start-SmokeProcess -Name "gateway" -Arguments @("run", "dev", "-w", "stream-gateway") -Environment @{
        GATEWAY_PORT = $gatewayPort
        GATEWAY_HOST = "127.0.0.1"
    } -ExpectedToken "stream-gateway" -ReportRoot $reportRoot
    $gateway.result.port = $gatewayPort
    $health = Wait-HttpOk -Url "http://127.0.0.1:$gatewayPort/health" -TimeoutSeconds $StartupTimeoutSeconds
    $gateway.result.status = "PASS"
    $gateway.result.evidence += "Health status $($health.StatusCode): $($health.Content)"

    $backend = Start-SmokeProcess -Name "backend" -Arguments @("run", "dev", "-w", "backend") -Environment @{
        GATEWAY_URL = "http://127.0.0.1:$gatewayPort/events"
        TICK_INTERVAL_MS = "250"
        COUNCIL_EXECUTION_BRIDGE_ENABLED = "false"
        COUNCIL_EXECUTION_MODE = "dry_run"
    } -ExpectedToken "backend" -ReportRoot $reportRoot
    Start-Sleep -Seconds $RunSeconds
    if ($backend.process.HasExited) {
        $backend.result.status = "FAIL"
        $backend.result.errors += "Backend exited early with code $($backend.process.ExitCode)."
    } else {
        $replay = Wait-HttpOk -Url "http://127.0.0.1:$gatewayPort/replay" -TimeoutSeconds $StartupTimeoutSeconds
        $payload = $replay.Content | ConvertFrom-Json
        $events = @($payload.events)
        if ($events.Count -gt 0) {
            $backend.result.status = "PASS"
            $backend.result.evidence += "Gateway replay returned $($events.Count) events after backend startup."
        } else {
            $backend.result.status = "FAIL"
            $backend.result.errors += "Gateway replay returned zero events after backend startup."
        }
    }

    $frontend = Start-SmokeProcess -Name "frontend" -Arguments @("run", "dev", "-w", "frontend", "--", "--host", "127.0.0.1", "--port", "$frontendPort") -Environment @{
        VITE_GATEWAY_WS_URL = "ws://127.0.0.1:$gatewayPort/ws"
    } -ExpectedToken "frontend" -ReportRoot $reportRoot
    $frontend.result.port = $frontendPort
    $front = Wait-HttpOk -Url "http://127.0.0.1:$frontendPort" -TimeoutSeconds $StartupTimeoutSeconds
    $frontend.result.status = "PASS"
    $frontend.result.evidence += "Frontend status $($front.StatusCode)."
} catch {
    $message = $_.Exception.Message
    if ($frontend -and $frontend.result.status -eq "PENDING") {
        $frontend.result.status = "FAIL"
        $frontend.result.errors += $message
    } elseif ($backend -and $backend.result.status -eq "PENDING") {
        $backend.result.status = "FAIL"
        $backend.result.errors += $message
    } elseif ($gateway -and $gateway.result.status -eq "PENDING") {
        $gateway.result.status = "FAIL"
        $gateway.result.errors += $message
    } else {
        $report.results += (New-SmokeResult -Name "runner" -Status "FAIL")
        $report.results[-1].errors += $message
    }
} finally {
    foreach ($entry in @($frontend, $backend, $gateway)) {
        if ($null -eq $entry) {
            continue
        }
        $resultRef = [ref]$entry.result
        Stop-OwnedProcessTree -RootPid $entry.process.Id -ExpectedToken $entry.expected_token -Result $resultRef
        $entry.result.ended_at = (Get-Date).ToString("s")
        $entry.result.stdout_tail = Get-LogTail -Path $entry.result.stdout_log
        $entry.result.stderr_tail = Get-LogTail -Path $entry.result.stderr_log
        $report.results += $entry.result
    }

    $preExisting = New-Object "System.Collections.Generic.HashSet[int]"
    foreach ($existingPid in $report.pre_existing_project_node_pids) {
        [void]$preExisting.Add([int]$existingPid)
    }
    $postCleanup = @(Get-ProjectNodeProcessIds | Where-Object { -not $preExisting.Contains([int]$_) })
    $report.post_cleanup_new_project_node_pids = @($postCleanup)
    if ($postCleanup.Count -gt 0) {
        $residual = New-SmokeResult -Name "cleanup" -Status "FAIL"
        $residual.errors += "New project Node/npm PIDs remained after cleanup: $($postCleanup -join ', ')."
        $report.results += $residual
    }
}

$failures = @($report.results | Where-Object { $_.status -ne "PASS" })
$report.summary = if ($failures.Count -eq 0) { "PASS" } else { "FAIL" }

$jsonPath = Join-Path $reportRoot "smoke-report.json"
$mdPath = Join-Path $reportRoot "smoke-report.md"
$report | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $jsonPath -Encoding UTF8

$lines = @()
$lines += "# V4 Smoke Report"
$lines += ""
$lines += "- Created: $($report.created_at)"
$lines += "- Summary: $($report.summary)"
$lines += "- Gateway port: $gatewayPort"
$lines += "- Frontend port: $frontendPort"
$lines += "- Local Node: $($report.local_node_dir)"
$lines += ""
$lines += "| Step | Status | Port | Root PID | Evidence | Errors |"
$lines += "| --- | --- | --- | --- | --- | --- |"
foreach ($result in $report.results) {
    $evidence = (($result.evidence | Select-Object -First 3) -join "<br>").Replace("|", "\|")
    $errors = (($result.errors | Select-Object -First 3) -join "<br>").Replace("|", "\|")
    $lines += "| $($result.name) | $($result.status) | $($result.port) | $($result.root_pid) | $evidence | $errors |"
}
$lines += ""
$lines += "Cleanup rule: only PIDs in the recorded process trees were considered, and each process command line had to match the project path plus the expected workspace token before termination."
$lines | Set-Content -LiteralPath $mdPath -Encoding UTF8

Write-Output "SMOKE_SUMMARY=$($report.summary)"
Write-Output "SMOKE_REPORT_JSON=$jsonPath"
Write-Output "SMOKE_REPORT_MD=$mdPath"
foreach ($result in $report.results) {
    Write-Output "SMOKE_STEP=$($result.name):$($result.status)"
}

if ($report.summary -ne "PASS") {
    exit 1
}

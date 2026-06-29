param(
    [int]$StartupTimeoutSeconds = 25,
    [int]$RunSeconds = 8,
    [string]$ReportDir = "reports\acceptance"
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

function New-StepResult {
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
        [int]$Minimum = 25000,
        [int]$Maximum = 32000
    )

    for ($attempt = 0; $attempt -lt 140; $attempt++) {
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
    $toolTokenMatch = $commandLine -match "(?i)(npm\.cmd|npm-cli\.js|node\.exe|node_modules|tsx)"

    return $ownedPathMatch -and ($workspaceTokenMatch -or $toolTokenMatch)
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
            $Result.Value.evidence += "Skipped cleanup for PID $processId because command line did not match current project and expected token."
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

function Start-AcceptanceProcess {
    param(
        [string]$Name,
        [string[]]$Arguments,
        [hashtable]$Environment = @{},
        [string]$ExpectedToken,
        [string]$ReportRoot
    )

    $result = New-StepResult -Name $Name
    $result.command = "npm $($Arguments -join ' ')"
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

function Get-ReplayPayload {
    param([string]$ReplayUrl)

    $payload = Invoke-RestMethod -Uri $ReplayUrl -TimeoutSec 5
    $events = @($payload.events)
    $types = @($events | ForEach-Object { [string]$_.type } | Where-Object { $_ } | Sort-Object -Unique)
    [ordered]@{
        events = $events
        types = $types
    }
}

function Test-ReplayContracts {
    param(
        [object[]]$Events,
        [string[]]$Types
    )

    $requiredTypes = @(
        "MARKET_TICK",
        "PERCEPTION_UPDATE",
        "MIND_STATE_UPDATE",
        "DECISION_EVENT",
        "AGENT_PROPOSAL",
        "AGENT_CRITIQUE",
        "COUNCIL_CONFLICT_UPDATE",
        "COUNCIL_VOTE",
        "RISK_VETO",
        "ARBITER_DECISION",
        "COUNTERFACTUAL_EVENT",
        "LEARNING_UPDATE"
    )
    $missingTypes = @($requiredTypes | Where-Object { $Types -notcontains $_ })
    $hasMemory = $Types -contains "MEMORY_WRITE" -or $Types -contains "AGENT_MEMORY_WRITE"
    $executionEvents = @($Events | Where-Object { $_.type -eq "EXECUTION_CANDIDATE" -or $_.type -eq "EXECUTION_INTENT" })
    $badExecution = @()
    foreach ($event in $executionEvents) {
        $payload = $event.payload
        if ($event.type -eq "EXECUTION_CANDIDATE") {
            if ($payload.shadow_mode -ne $true -or $payload.approved_for_live -ne $false) {
                $badExecution += $event.id
            }
        }
        if ($event.type -eq "EXECUTION_INTENT") {
            if ($payload.dry_run -ne $true -or $payload.execution_allowed -ne $false -or $payload.approved_for_live -ne $false) {
                $badExecution += $event.id
            }
            if ($payload.risk_controls.okx_call_allowed -ne $false -or $payload.risk_controls.trade_engine_call_allowed -ne $false) {
                $badExecution += $event.id
            }
        }
    }

    [ordered]@{
        missing_types = $missingTypes
        has_memory_event = $hasMemory
        execution_event_count = $executionEvents.Count
        bad_execution_events = $badExecution
        ok = ($missingTypes.Count -eq 0 -and $hasMemory -and $badExecution.Count -eq 0)
    }
}

function Add-AuditOnlyExecutionSeed {
    param(
        [string]$GatewayEventsUrl,
        [string]$Stamp
    )

    $now = (Get-Date).ToUniversalTime().ToString("o")
    $event = [ordered]@{
        id = "acceptance_execution_candidate_$Stamp"
        timestamp = $now
        type = "EXECUTION_CANDIDATE"
        source = "chief_arbiter"
        payload = [ordered]@{
            candidate_id = "acceptance_candidate_$Stamp"
            decision_id = "acceptance_decision_$Stamp"
            timestamp = [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()
            symbol = "BTC-USDT-SWAP"
            action = "BUY"
            shadow_mode = $true
            approved_for_live = $false
            validation_status = "blocked_shadow_mode"
            required_gates = @("RiskSentinel", "SafePromotionGate", "ExecutionValidationLayer", "HumanApproval")
            reason = "Stage 1.5 acceptance seed: audit-only replay coverage. No order, OKX call, Trade Engine call, or execution approval."
        }
    }
    $body = $event | ConvertTo-Json -Depth 8
    Invoke-RestMethod -Method Post -Uri $GatewayEventsUrl -Body $body -ContentType "application/json; charset=utf-8" -TimeoutSec 5 | Out-Null
    return $event.id
}

function Invoke-PythonJson {
    param(
        [string]$Code,
        [string]$StdoutLog,
        [string]$StderrLog,
        [string]$ScriptPath,
        [hashtable]$Environment = @{}
    )

    foreach ($key in $Environment.Keys) {
        [Environment]::SetEnvironmentVariable($key, [string]$Environment[$key], "Process")
    }

    Set-Content -LiteralPath $ScriptPath -Value $Code -Encoding UTF8
    & python $ScriptPath > $StdoutLog 2> $StderrLog
    $exitCode = $LASTEXITCODE
    $stdout = Get-Content -LiteralPath $StdoutLog -Raw -ErrorAction SilentlyContinue
    if ($exitCode -ne 0) {
        $stderr = Get-Content -LiteralPath $StderrLog -Raw -ErrorAction SilentlyContinue
        throw "Python validation failed with exit code $exitCode. stdout=$stdout stderr=$stderr"
    }
    $line = @($stdout -split "`r?`n" | Where-Object { $_.Trim().Length -gt 0 } | Select-Object -Last 1)
    if (-not $line) {
        throw "Python validation did not print JSON."
    }
    return $line | ConvertFrom-Json
}

$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$reportRoot = Join-Path (Resolve-Path ".").Path (Join-Path $ReportDir "pyside-v4-replay-e2e-$stamp")
New-Item -ItemType Directory -Force -Path $reportRoot | Out-Null

$gatewayPort = Get-FreeTcpPort
$deadPort = Get-FreeTcpPort
while ($deadPort -eq $gatewayPort) {
    $deadPort = Get-FreeTcpPort
}

$gatewayUrl = "http://127.0.0.1:$gatewayPort"
$gatewayEventsUrl = "$gatewayUrl/events"
$replayUrl = "$gatewayUrl/replay"
$deadReplayUrl = "http://127.0.0.1:$deadPort/replay"

$report = [ordered]@{
    created_at = (Get-Date).ToString("s")
    project_root = $projectRoot
    local_node_dir = $env:MISSION_CONTROL_LOCAL_NODE_DIR
    gateway_url = $gatewayUrl
    backend_gateway_url = $gatewayEventsUrl
    replay_url = $replayUrl
    fallback_test_url = $deadReplayUrl
    event_count = 0
    event_types = @()
    seeded_execution_audit_event = $false
    seeded_execution_audit_event_id = $null
    contract_check = $null
    pyside_positive = $null
    pyside_fallback = $null
    results = @()
    summary = "PENDING"
}

$gateway = $null
$backend = $null

try {
    $coreBuild = New-StepResult -Name "core_build"
    $coreBuild.command = "npm run build -w core"
    $coreBuild.stdout_log = Join-Path $reportRoot "core_build.stdout.log"
    $coreBuild.stderr_log = Join-Path $reportRoot "core_build.stderr.log"
    & npm.cmd run build -w core > $coreBuild.stdout_log 2> $coreBuild.stderr_log
    if ($LASTEXITCODE -ne 0) {
        $coreBuild.status = "FAIL"
        $coreBuild.errors += "Core build failed."
        $report.results += $coreBuild
        throw "Core build failed; see $($coreBuild.stderr_log)"
    }
    $coreBuild.status = "PASS"
    $coreBuild.evidence += "Shared core built for workspace imports."
    $report.results += $coreBuild

    $gateway = Start-AcceptanceProcess -Name "gateway" -Arguments @("run", "dev", "-w", "stream-gateway") -Environment @{
        GATEWAY_PORT = $gatewayPort
        GATEWAY_HOST = "127.0.0.1"
        EVENT_REPLAY_SIZE = "1200"
    } -ExpectedToken "stream-gateway" -ReportRoot $reportRoot
    $gateway.result.port = $gatewayPort
    $health = Wait-HttpOk -Url "$gatewayUrl/health" -TimeoutSeconds $StartupTimeoutSeconds
    $gateway.result.status = "PASS"
    $gateway.result.evidence += "Health status $($health.StatusCode): $($health.Content)"

    $backend = Start-AcceptanceProcess -Name "backend" -Arguments @("run", "dev", "-w", "backend") -Environment @{
        GATEWAY_URL = $gatewayEventsUrl
        TICK_INTERVAL_MS = "120"
        MARKET_SYMBOL = "BTC-USDT-SWAP"
        COUNCIL_EXECUTION_BRIDGE_ENABLED = "true"
        COUNCIL_EXECUTION_MODE = "dry_run"
        COUNCIL_EXECUTION_KILL_SWITCH = "false"
        COUNCIL_EXECUTION_AUDIT_DIR = "reports/acceptance/pyside-v4-replay-e2e-$stamp/council_execution"
    } -ExpectedToken "backend" -ReportRoot $reportRoot
    Start-Sleep -Seconds $RunSeconds
    if ($backend.process.HasExited) {
        $backend.result.status = "FAIL"
        $backend.result.errors += "Backend exited early with code $($backend.process.ExitCode)."
        throw "Backend exited early."
    }

    $replayData = Get-ReplayPayload -ReplayUrl $replayUrl
    $events = @($replayData.events)
    $types = @($replayData.types)
    if ($events.Count -eq 0) {
        throw "Gateway replay returned zero events."
    }

    if ($types -notcontains "EXECUTION_CANDIDATE" -and $types -notcontains "EXECUTION_INTENT") {
        $seedId = Add-AuditOnlyExecutionSeed -GatewayEventsUrl $gatewayEventsUrl -Stamp $stamp
        $report.seeded_execution_audit_event = $true
        $report.seeded_execution_audit_event_id = $seedId
        Start-Sleep -Milliseconds 300
        $replayData = Get-ReplayPayload -ReplayUrl $replayUrl
        $events = @($replayData.events)
        $types = @($replayData.types)
    }

    $contract = Test-ReplayContracts -Events $events -Types $types
    $report.event_count = $events.Count
    $report.event_types = $types
    $report.contract_check = $contract

    $backend.result.status = if ($contract.ok) { "PASS" } else { "FAIL" }
    $backend.result.evidence += "Replay URL: $replayUrl"
    $backend.result.evidence += "Replay returned $($events.Count) events."
    $backend.result.evidence += "Event types: $($types -join ', ')"
    if ($report.seeded_execution_audit_event) {
        $backend.result.evidence += "Seeded audit-only execution event for acceptance coverage: $($report.seeded_execution_audit_event_id)."
    }
    if (-not $contract.ok) {
        $backend.result.errors += "Missing types: $($contract.missing_types -join ', '); has_memory=$($contract.has_memory_event); bad_execution=$($contract.bad_execution_events -join ', ')"
        throw "Replay contract check failed."
    }

    $positiveCode = @'
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path.cwd() / "src"))

from PySide6.QtWidgets import QApplication
from trading_system.mission_control.control_room import MissionControlPage
from trading_system.mission_control.models import MissionControlSnapshot
from trading_system.mission_control.v4_events.adapter import V4ReplayAdapter
from trading_system.mission_control.view_model import MissionControlViewModel

app = QApplication.instance() or QApplication([])
overlay = V4ReplayAdapter(ttl_seconds=0).overlay()
model = MissionControlViewModel.from_snapshot(MissionControlSnapshot()).with_v4_overlay(overlay)
page = MissionControlPage()
page.update_view(model)
types = sorted({event.event_type for event in overlay.events})
episode_text = "\n".join(f"{item.title} {item.body} {item.badge}" for item in model.episodes)
timeline_text = "\n".join(f"{item.title} {item.detail}" for item in model.timeline)
result = {
    "source_label": overlay.source_status.label,
    "event_count": len(overlay.events),
    "event_types": types,
    "online_status": model.online_status,
    "council_status": model.council.status,
    "council_summary": model.council.summary,
    "council_risk_note": model.council.risk_note,
    "council_dry_run_note": model.council.dry_run_note,
    "counterfactual_source": model.counterfactual.source,
    "counterfactual_if_trade": model.counterfactual.if_trade,
    "counterfactual_if_wait": model.counterfactual.if_wait,
    "episode_count": len(model.episodes),
    "episode_text": episode_text,
    "timeline_text": timeline_text,
    "page_class": page.__class__.__name__,
}
assert result["source_label"] == "V4_REPLAY_EVENT", result
assert result["event_count"] > 0, result
assert "AGENT_PROPOSAL" in types, result
assert "COUNCIL_VOTE" in types, result
assert "ARBITER_DECISION" in types, result
assert "COUNTERFACTUAL_EVENT" in types, result
assert "V4_REPLAY_EVENT" in result["council_status"], result
assert "Final=" in result["council_summary"] or "Consensus=" in result["council_summary"], result
assert "V4_REPLAY_EVENT" in result["counterfactual_source"], result
assert "actual=" in result["counterfactual_if_trade"], result
assert result["episode_count"] > 0, result
assert "V4_REPLAY_EVENT" in result["episode_text"], result
if "EXECUTION_CANDIDATE" in types or "EXECUTION_INTENT" in types:
    audit_text = "\n".join([
        result["council_dry_run_note"],
        result["timeline_text"],
        result["episode_text"],
    ])
    assert "audit-only" in audit_text or "execution_allowed=false" in audit_text, result
print(json.dumps(result, ensure_ascii=False))
'@

    $positive = New-StepResult -Name "pyside_positive_replay"
    $positive.command = "python -c <pyside positive replay validation>"
    $positive.stdout_log = Join-Path $reportRoot "pyside_positive.stdout.log"
    $positive.stderr_log = Join-Path $reportRoot "pyside_positive.stderr.log"
    $positiveResult = Invoke-PythonJson -Code $positiveCode -StdoutLog $positive.stdout_log -StderrLog $positive.stderr_log -ScriptPath (Join-Path $reportRoot "pyside_positive_check.py") -Environment @{
        MISSION_CONTROL_V4_REPLAY_URL = $replayUrl
        MISSION_CONTROL_V4_REPLAY_TTL_SECONDS = "0"
        MISSION_CONTROL_ALLOW_OKX_READS = "0"
        QT_QPA_PLATFORM = "offscreen"
    }
    $positive.status = "PASS"
    $positive.evidence += "PySide source label: $($positiveResult.source_label)"
    $positive.evidence += "PySide council status: $($positiveResult.council_status)"
    $positive.evidence += "PySide counterfactual source: $($positiveResult.counterfactual_source)"
    $report.pyside_positive = $positiveResult
    $report.results += $positive

    $fallbackCode = @'
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path.cwd() / "src"))

from PySide6.QtWidgets import QApplication
from trading_system.mission_control.control_room import MissionControlPage
from trading_system.mission_control.models import MissionControlSnapshot
from trading_system.mission_control.v4_events.adapter import V4ReplayAdapter
from trading_system.mission_control.view_model import MissionControlViewModel

app = QApplication.instance() or QApplication([])
overlay = V4ReplayAdapter(ttl_seconds=0).overlay()
model = MissionControlViewModel.from_snapshot(MissionControlSnapshot()).with_v4_overlay(overlay)
page = MissionControlPage()
page.update_view(model)
result = {
    "source_label": overlay.source_status.label,
    "ok": overlay.source_status.ok,
    "message": overlay.source_status.message,
    "online_status": model.online_status,
    "council_status": model.council.status,
    "page_class": page.__class__.__name__,
}
assert result["source_label"] != "V4_REPLAY_EVENT", result
assert result["source_label"] in {"LOCAL_EVENT_FILE", "FALLBACK", "MISSING"}, result
print(json.dumps(result, ensure_ascii=False))
'@

    $fallback = New-StepResult -Name "pyside_fallback_replay"
    $fallback.command = "python -c <pyside fallback validation>"
    $fallback.stdout_log = Join-Path $reportRoot "pyside_fallback.stdout.log"
    $fallback.stderr_log = Join-Path $reportRoot "pyside_fallback.stderr.log"
    $fallbackResult = Invoke-PythonJson -Code $fallbackCode -StdoutLog $fallback.stdout_log -StderrLog $fallback.stderr_log -ScriptPath (Join-Path $reportRoot "pyside_fallback_check.py") -Environment @{
        MISSION_CONTROL_V4_REPLAY_URL = $deadReplayUrl
        MISSION_CONTROL_V4_REPLAY_TTL_SECONDS = "0"
        MISSION_CONTROL_ALLOW_OKX_READS = "0"
        QT_QPA_PLATFORM = "offscreen"
    }
    $fallback.status = "PASS"
    $fallback.evidence += "Fallback source label: $($fallbackResult.source_label)"
    $fallback.evidence += "Fallback message: $($fallbackResult.message)"
    $report.pyside_fallback = $fallbackResult
    $report.results += $fallback
} catch {
    $message = $_.Exception.Message
    $runner = New-StepResult -Name "runner" -Status "FAIL"
    $runner.errors += $message
    $report.results += $runner
} finally {
    foreach ($entry in @($backend, $gateway)) {
        if ($null -eq $entry) {
            continue
        }
        $resultRef = [ref]$entry.result
        Stop-OwnedProcessTree -RootPid $entry.process.Id -ExpectedToken $entry.expected_token -Result $resultRef
        $entry.result.stdout_tail = Get-LogTail -Path $entry.result.stdout_log
        $entry.result.stderr_tail = Get-LogTail -Path $entry.result.stderr_log
        $report.results += $entry.result
    }
}

$failures = @($report.results | Where-Object { $_.status -ne "PASS" })
$report.summary = if ($failures.Count -eq 0) { "PASS" } else { "FAIL" }

$jsonPath = Join-Path $reportRoot "pyside-v4-replay-e2e-report.json"
$mdPath = Join-Path $reportRoot "pyside-v4-replay-e2e-report.md"
$report | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath $jsonPath -Encoding UTF8

$lines = @()
$lines += "# PySide V4 Replay E2E Acceptance Report"
$lines += ""
$lines += "- Created: $($report.created_at)"
$lines += "- Summary: $($report.summary)"
$lines += "- Gateway URL: $($report.gateway_url)"
$lines += "- Backend event URL: $($report.backend_gateway_url)"
$lines += "- Replay URL: $($report.replay_url)"
$lines += "- Replay event count: $($report.event_count)"
$lines += "- Replay event types: $($report.event_types -join ', ')"
$lines += "- Seeded audit-only execution event: $($report.seeded_execution_audit_event)"
if ($report.seeded_execution_audit_event_id) {
    $lines += "- Seeded event id: $($report.seeded_execution_audit_event_id)"
}
$lines += "- Safety: PySide validation used GET /replay only; no OKX, Trade Engine, order, or command path is called."
$lines += ""
$lines += "| Step | Status | Port | Root PID | Evidence | Errors |"
$lines += "| --- | --- | --- | --- | --- | --- |"
foreach ($result in $report.results) {
    $evidence = (($result.evidence | Select-Object -First 4) -join "<br>").Replace("|", "\|")
    $errors = (($result.errors | Select-Object -First 4) -join "<br>").Replace("|", "\|")
    $lines += "| $($result.name) | $($result.status) | $($result.port) | $($result.root_pid) | $evidence | $errors |"
}
$lines += ""
$lines += "Cleanup rule: only PIDs in recorded process trees were considered, and every process command line had to match the current project path plus the expected workspace token before termination."
$lines | Set-Content -LiteralPath $mdPath -Encoding UTF8

Write-Output "PYSIDE_V4_REPLAY_E2E_SUMMARY=$($report.summary)"
Write-Output "PYSIDE_V4_REPLAY_E2E_REPORT_JSON=$jsonPath"
Write-Output "PYSIDE_V4_REPLAY_E2E_REPORT_MD=$mdPath"
Write-Output "PYSIDE_V4_REPLAY_URL=$replayUrl"
Write-Output "PYSIDE_V4_REPLAY_EVENT_COUNT=$($report.event_count)"
Write-Output "PYSIDE_V4_REPLAY_EVENT_TYPES=$($report.event_types -join ',')"
foreach ($result in $report.results) {
    Write-Output "PYSIDE_V4_REPLAY_STEP=$($result.name):$($result.status)"
}

if ($report.summary -ne "PASS") {
    exit 1
}

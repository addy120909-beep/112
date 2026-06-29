param(
    [int]$StartupTimeoutSeconds = 25,
    [int]$RunSeconds = 8,
    [string]$ReportDir = "reports\acceptance",
    [switch]$RestartGateway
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

$runId = Get-Date -Format "yyyyMMdd-HHmmss"
$reportPath = Join-Path $projectRoot (Join-Path $ReportDir "pyside-v4-live-ui-stage2d-smoke-$runId.md")
$logDir = Join-Path $projectRoot (Join-Path $ReportDir "pyside-v4-live-ui-stage2d-smoke-$runId")
New-Item -ItemType Directory -Force -Path $logDir | Out-Null

$started = New-Object "System.Collections.Generic.List[object]"
$results = New-Object "System.Collections.Generic.List[object]"

function Add-Result {
    param(
        [string]$Name,
        [string]$Status,
        [string]$Notes = ""
    )
    $results.Add([ordered]@{ name = $Name; status = $Status; notes = $Notes }) | Out-Null
}

function Test-PortFree {
    param([int]$Port)
    $listener = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
    return $null -eq $listener
}

function Get-FreeTcpPort {
    param(
        [int]$Minimum = 25000,
        [int]$Maximum = 33000
    )
    for ($attempt = 0; $attempt -lt 160; $attempt++) {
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

function Test-OwnedStage2DProcess {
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
    $encodedProjectMatch = $commandLine -like "*ai%E8%BD%AF%E4%BB%B6*"
    $tokenMatch = $ExpectedToken -and $commandLine.IndexOf($ExpectedToken, [System.StringComparison]::OrdinalIgnoreCase) -ge 0
    $toolMatch = $commandLine -match "(?i)(powershell|npm\.cmd|npm-cli\.js|node\.exe|node_modules|tsx|python\.exe)"
    return ($projectMatch -or $nodeMatch -or $encodedProjectMatch) -and ($tokenMatch -or $toolMatch)
}

function Stop-OwnedStage2DProcessTree {
    param(
        [int]$RootPid,
        [string]$ExpectedToken
    )
    $treeIds = @(Get-ProcessTreeIds -RootPid $RootPid | Sort-Object -Descending)
    foreach ($processId in $treeIds) {
        $process = Get-Process -Id $processId -ErrorAction SilentlyContinue
        if (-not $process) {
            continue
        }
        if (-not (Test-OwnedStage2DProcess -ProcessId $processId -ExpectedToken $ExpectedToken)) {
            Add-Result "cleanup:$processId" "SKIPPED" "Skipped cleanup for PID $processId because CommandLine did not match current project and expected token."
            continue
        }
        Stop-Process -Id $processId -Force -ErrorAction Stop
        Add-Result "cleanup:$processId" "PASS" "Stopped owned PID $processId."
    }
}

function Wait-HttpOk {
    param(
        [string]$Url,
        [int]$TimeoutSeconds
    )
    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    $lastError = ""
    while ((Get-Date) -lt $deadline) {
        try {
            $response = Invoke-WebRequest -Uri $Url -TimeoutSec 3
            if ($response.StatusCode -ge 200 -and $response.StatusCode -lt 300) {
                return
            }
            $lastError = "HTTP $($response.StatusCode)"
        } catch {
            $lastError = $_.Exception.Message
        }
        Start-Sleep -Milliseconds 500
    }
    throw "Timed out waiting for $Url. Last error: $lastError"
}

function Start-Stage2DProcess {
    param(
        [string]$Name,
        [string]$Token,
        [string]$Command,
        [string]$StdoutName,
        [string]$StderrName
    )
    $stdout = Join-Path $logDir $StdoutName
    $stderr = Join-Path $logDir $StderrName
    $wrapped = "Set-Location -LiteralPath '$projectRoot'; . '$scriptDir\use_local_node.ps1' -Quiet; $Command"
    $process = Start-Process `
        -FilePath "powershell" `
        -ArgumentList @("-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", $wrapped) `
        -WorkingDirectory $projectRoot `
        -WindowStyle Hidden `
        -RedirectStandardOutput $stdout `
        -RedirectStandardError $stderr `
        -PassThru
    $started.Add([ordered]@{ name = $Name; token = $Token; pid = [int]$process.Id; stdout = $stdout; stderr = $stderr }) | Out-Null
    Add-Result "start:$Name" "PASS" "PID=$($process.Id); token=$Token"
    return $process
}

function Write-SmokeReport {
    param([string]$Decision)
    $lines = New-Object "System.Collections.Generic.List[string]"
    $lines.Add("# PySide V4 Live UI Stage 2D Smoke Report") | Out-Null
    $lines.Add("") | Out-Null
    $lines.Add("Date: $(Get-Date -Format s)") | Out-Null
    $lines.Add("") | Out-Null
    $lines.Add("Decision: $Decision") | Out-Null
    $lines.Add("") | Out-Null
    $lines.Add("## Safety") | Out-Null
    $lines.Add("") | Out-Null
    $lines.Add("- Auto-selected free ports: YES") | Out-Null
    $lines.Add("- Records started PIDs: YES") | Out-Null
    $lines.Add("- Cleans only own PIDs: YES") | Out-Null
    $lines.Add("- Verifies CommandLine before cleanup: YES") | Out-Null
    $lines.Add("- Does not kill non-project process: YES") | Out-Null
    $lines.Add("- Old unsafe E2E scripts not used: YES") | Out-Null
    $lines.Add("") | Out-Null
    $lines.Add("## Processes") | Out-Null
    $lines.Add("") | Out-Null
    $lines.Add("| name | pid | command line | stdout | stderr |") | Out-Null
    $lines.Add("| --- | --- | --- | --- | --- |") | Out-Null
    foreach ($item in $started) {
        $commandLine = (Get-ProcessCommandLine -ProcessId $item.pid).Replace("|", "\|")
        $stdoutPath = [string]$item.stdout
        $stderrPath = [string]$item.stderr
        $lines.Add("| $($item.name) | $($item.pid) | $commandLine | $stdoutPath | $stderrPath |") | Out-Null
    }
    $lines.Add("") | Out-Null
    $lines.Add("## Results") | Out-Null
    $lines.Add("") | Out-Null
    $lines.Add("| check | result | notes |") | Out-Null
    $lines.Add("| --- | --- | --- |") | Out-Null
    foreach ($result in $results) {
        $notes = ([string]$result.notes).Replace("|", "\|")
        $lines.Add("| $($result.name) | $($result.status) | $notes |") | Out-Null
    }
    $lines.Add("") | Out-Null
    if (-not $RestartGateway) {
        $lines.Add("Gateway restart full smoke: DEFERRED. This runner validates live connect, gateway-down fallback/degraded behavior, and no unsafe process kill proof.") | Out-Null
    }
    Set-Content -LiteralPath $reportPath -Value $lines -Encoding UTF8
}

function Invoke-PysideProbe {
    param(
        [string]$Mode,
        [string]$ExpectedCsv
    )
    $probePath = Join-Path $logDir "stage2d_probe_$Mode.py"
    $outPath = Join-Path $logDir "stage2d_probe_$Mode.out.txt"
    $errPath = Join-Path $logDir "stage2d_probe_$Mode.err.txt"
    $code = @'
from __future__ import annotations

import json
import os
import sys
import time
import traceback
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(os.environ["STAGE2D_PROJECT_ROOT"])
sys.path.insert(0, str(ROOT / "src"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QLabel, QPushButton
from trading_system.mission_control.models import MissionControlSnapshot
import trading_system.mission_control.window as window_module


class SmokeReader:
    def snapshot(self) -> MissionControlSnapshot:
        return MissionControlSnapshot()


window_module.MissionControlReader = lambda: SmokeReader()
MissionControlWindow = window_module.MissionControlWindow

expected = [item for item in os.environ["STAGE2D_EXPECTED_LABELS"].split(",") if item]
mode = os.environ["STAGE2D_PROBE_MODE"]
run_seconds = float(os.environ.get("STAGE2D_RUN_SECONDS", "8"))

app = QApplication.instance() or QApplication([])
window = MissionControlWindow(refresh_ms=60000)
deadline = time.time() + run_seconds
found = False
labels = []
last_exception = ""
session_snapshot = {}

while time.time() < deadline:
    app.processEvents()
    try:
        window.apply_snapshot(MissionControlSnapshot())
    except Exception:
        last_exception = traceback.format_exc()
    app.processEvents()
    labels = [label.text() for label in window.findChildren(QLabel)]
    text = "\n".join(labels)
    try:
        snap = window.live_observation.snapshot()
        diagnostics = snap.diagnostics
        client_diag = window.live_observation.bridge.client.diagnostics_snapshot()
        session_snapshot = {
            "source_label": snap.source_status.label,
            "connection_state": snap.connection_state,
            "cache_size": diagnostics.cache.cache_size,
            "live_ingested": diagnostics.cache.live_ingested,
            "replay_ingested": diagnostics.cache.replay_ingested,
            "local_file_ingested": diagnostics.cache.local_file_ingested,
            "client_state": client_diag.state.value,
            "client_received_count": client_diag.received_count,
            "client_normalized_count": client_diag.normalized_count,
            "client_last_error": client_diag.last_error,
        }
    except Exception:
        session_snapshot = {"snapshot_error": traceback.format_exc()}
    if any(item in text for item in expected):
        found = True
        break
    time.sleep(0.25)

buttons = [button.text() for button in window.findChildren(QPushButton)]
payload = {
    "mode": mode,
    "found": found,
    "expected": expected,
    "button_count": len(buttons),
    "forbidden_buttons": buttons,
    "last_exception": last_exception,
    "session_snapshot": session_snapshot,
    "sample_labels": labels[:12],
}
print(json.dumps(payload, ensure_ascii=False, indent=2))
window.close()
app.quit()
if not found:
    raise SystemExit(2)
if buttons:
    raise SystemExit(3)
'@
    Set-Content -LiteralPath $probePath -Value $code -Encoding UTF8
    $env:STAGE2D_PROJECT_ROOT = $projectRoot
    $env:STAGE2D_EXPECTED_LABELS = $ExpectedCsv
    $env:STAGE2D_PROBE_MODE = $Mode
    $env:STAGE2D_RUN_SECONDS = [string]$RunSeconds
    $env:PYTHONIOENCODING = "utf-8"
    $probe = Start-Process `
        -FilePath "python" `
        -ArgumentList @($probePath) `
        -WorkingDirectory $projectRoot `
        -WindowStyle Hidden `
        -RedirectStandardOutput $outPath `
        -RedirectStandardError $errPath `
        -Wait `
        -PassThru
    if ($probe.ExitCode -ne 0) {
        $errorText = ""
        if (Test-Path -LiteralPath $errPath) {
            $errorText = (Get-Content -LiteralPath $errPath -Raw -ErrorAction SilentlyContinue)
        }
        throw "PySide probe $Mode failed with exit code $($probe.ExitCode). $errorText See $outPath and $errPath"
    }
    Add-Result "pyside-probe:$Mode" "PASS" "Expected labels: $ExpectedCsv; output=$outPath"
}

$gatewayPort = Get-FreeTcpPort
$gatewayUrl = "http://127.0.0.1:$gatewayPort"
$wsUrl = "ws://127.0.0.1:$gatewayPort/ws"
$replayUrl = "$gatewayUrl/replay"
Add-Result "port-select" "PASS" "gateway=$gatewayPort"

try {
    $env:MISSION_CONTROL_ENABLE_V4_LIVE_WS = "1"
    $env:MISSION_CONTROL_V4_WS_URL = $wsUrl
    $env:MISSION_CONTROL_V4_REPLAY_URL = $replayUrl
    $env:MISSION_CONTROL_V4_LIVE_FLUSH_MS = "300"
    $env:MISSION_CONTROL_V4_LIVE_RECONNECT_INITIAL_MS = "300"
    $env:MISSION_CONTROL_V4_LIVE_RECONNECT_MAX_ATTEMPTS = "3"
    $env:QT_QPA_PLATFORM = "offscreen"
    $env:PYTHONIOENCODING = "utf-8"
    $env:PYTHONPATH = (Join-Path $projectRoot "src")

    $gateway = Start-Stage2DProcess `
        -Name "stream-gateway" `
        -Token "stage2d-gateway" `
        -Command "`$env:GATEWAY_HOST='127.0.0.1'; `$env:GATEWAY_PORT='$gatewayPort'; npm run dev -w stream-gateway" `
        -StdoutName "gateway.stdout.log" `
        -StderrName "gateway.stderr.log"
    Wait-HttpOk -Url "$gatewayUrl/health" -TimeoutSeconds $StartupTimeoutSeconds
    Add-Result "gateway-health" "PASS" "$gatewayUrl/health"

    $backend = Start-Stage2DProcess `
        -Name "backend" `
        -Token "stage2d-backend" `
        -Command "`$env:GATEWAY_URL='$gatewayUrl/events'; `$env:TICK_INTERVAL_MS='500'; npm run dev -w backend" `
        -StdoutName "backend.stdout.log" `
        -StderrName "backend.stderr.log"
    Start-Sleep -Seconds 3
    Add-Result "backend-warmup" "PASS" "Backend allowed to publish read-only documentary events."

    Invoke-PysideProbe -Mode "live" -ExpectedCsv "V4_LIVE_WS_EVENT"

    Stop-OwnedStage2DProcessTree -RootPid $gateway.Id -ExpectedToken "stage2d-gateway"
    Add-Result "gateway-down" "PASS" "Stopped only the gateway process tree started by this runner."
    Start-Sleep -Seconds 1

    Invoke-PysideProbe -Mode "gateway-down" -ExpectedCsv "DEGRADED_CACHED,DISCONNECTED,LOCAL_EVENT_FILE,FALLBACK,MISSING,ERROR,STALE"

    if ($RestartGateway) {
        $gateway2 = Start-Stage2DProcess `
            -Name "stream-gateway-restart" `
            -Token "stage2d-gateway-restart" `
            -Command "`$env:GATEWAY_HOST='127.0.0.1'; `$env:GATEWAY_PORT='$gatewayPort'; npm run dev -w stream-gateway" `
            -StdoutName "gateway-restart.stdout.log" `
            -StderrName "gateway-restart.stderr.log"
        Wait-HttpOk -Url "$gatewayUrl/health" -TimeoutSeconds $StartupTimeoutSeconds
        Add-Result "gateway-restart" "PASS" "Restarted gateway on original selected port."
        Invoke-PysideProbe -Mode "restart-live" -ExpectedCsv "V4_LIVE_WS_EVENT,RECONNECTING,DEGRADED_CACHED"
        Stop-OwnedStage2DProcessTree -RootPid $gateway2.Id -ExpectedToken "stage2d-gateway-restart"
    } else {
        Add-Result "gateway-restart" "DEFERRED" "Use -RestartGateway for full restart smoke."
    }

    Write-SmokeReport -Decision "PASS_STAGE2D_SAFE_SMOKE"
    Write-Host "Stage 2D smoke PASS: $reportPath"
} catch {
    Add-Result "smoke" "FAIL" $_.Exception.Message
    Write-SmokeReport -Decision "FAIL_STAGE2D_SAFE_SMOKE"
    throw
} finally {
    foreach ($item in @($started | Sort-Object -Property pid -Descending)) {
        Stop-OwnedStage2DProcessTree -RootPid $item.pid -ExpectedToken $item.token
    }
}

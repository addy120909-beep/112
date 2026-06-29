from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


SCRIPT = ROOT / "scripts" / "run_pyside_v4_live_ui_stage2d_smoke.ps1"


class Stage2DSmokeRunnerSafetyTest(unittest.TestCase):
    def test_smoke_runner_exists(self) -> None:
        self.assertTrue(SCRIPT.exists())

    def test_smoke_runner_auto_selects_free_ports(self) -> None:
        source = SCRIPT.read_text(encoding="utf-8")

        self.assertIn("function Get-FreeTcpPort", source)
        self.assertIn("function Test-PortFree", source)
        self.assertIn("Get-Random", source)
        self.assertIn("Test-PortFree -Port $port", source)

    def test_smoke_runner_records_started_pids(self) -> None:
        source = SCRIPT.read_text(encoding="utf-8")

        self.assertIn("$started = New-Object", source)
        self.assertIn("pid = [int]$process.Id", source)
        self.assertIn("Start-Stage2DProcess", source)

    def test_smoke_runner_verifies_command_line_before_cleanup(self) -> None:
        source = SCRIPT.read_text(encoding="utf-8")

        self.assertIn("function Get-ProcessCommandLine", source)
        self.assertIn("function Test-OwnedStage2DProcess", source)
        self.assertIn("Test-OwnedStage2DProcess -ProcessId $processId -ExpectedToken $ExpectedToken", source)
        self.assertIn("Stop-OwnedStage2DProcessTree", source)

    def test_smoke_runner_does_not_kill_non_project_processes(self) -> None:
        source = SCRIPT.read_text(encoding="utf-8")
        lowered = source.lower()

        self.assertNotIn("taskkill", lowered)
        self.assertNotIn("stop-process -name", lowered)
        self.assertNotIn("get-nettcpconnection | stop-process", lowered)
        self.assertNotIn("owningprocess | stop-process", lowered)
        self.assertIn("Skipped cleanup for PID", source)
        self.assertIn("$projectRoot", source)

    def test_smoke_runner_stops_only_own_pid_variable(self) -> None:
        source = SCRIPT.read_text(encoding="utf-8")

        self.assertIn("Stop-Process -Id $processId -Force", source)
        self.assertNotIn("Stop-Process -Id $listener", source)
        self.assertNotIn("Stop-Process -Id $owner", source)
        self.assertNotIn("Stop-Process -Id $pid", source)

    def test_smoke_runner_sets_read_only_live_env(self) -> None:
        source = SCRIPT.read_text(encoding="utf-8")

        self.assertIn("MISSION_CONTROL_ENABLE_V4_LIVE_WS", source)
        self.assertIn("MISSION_CONTROL_V4_WS_URL", source)
        self.assertIn("MISSION_CONTROL_V4_REPLAY_URL", source)
        self.assertIn("MISSION_CONTROL_V4_LIVE_FLUSH_MS", source)
        self.assertNotIn("OKX_API_KEY", source)
        self.assertNotIn("PYTHON_TRADE_ENGINE", source)

    def test_smoke_runner_does_not_run_old_replay_e2e_script(self) -> None:
        source = SCRIPT.read_text(encoding="utf-8")

        self.assertNotIn("run_pyside_v4_replay_e2e.ps1", source)


if __name__ == "__main__":
    unittest.main()

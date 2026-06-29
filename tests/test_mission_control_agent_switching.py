from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path
from typing import Any
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from PySide6.QtWidgets import QApplication, QPushButton

from trading_system.mission_control.models import MissionControlSnapshot
from trading_system.mission_control.view_model import MissionControlViewModel
from trading_system.mission_control.window import MissionControlWindow


class MissionControlAgentSwitchingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def test_available_agents_and_default_selection(self) -> None:
        model = MissionControlViewModel.from_snapshot(MissionControlSnapshot())
        ids = [agent.agent_id for agent in model.available_agents]
        for expected in [
            "TraderAgent",
            "ConservativeGuardian",
            "MomentumScout",
            "ArbitrageSpecialist",
            "ContrarianAnalyst",
            "RiskSentinel",
            "ChiefArbiter",
        ]:
            self.assertIn(expected, ids)
        self.assertEqual(model.selected_agent_id, "TraderAgent")

    def test_switching_changes_only_view_model_state(self) -> None:
        model = MissionControlViewModel.from_snapshot(MissionControlSnapshot())
        risk = model.with_selected_agent("RiskSentinel")
        arbiter = model.with_selected_agent("ChiefArbiter")
        momentum = model.with_selected_agent("MomentumScout")
        guardian = model.with_selected_agent("ConservativeGuardian")

        self.assertEqual(risk.selected_agent_id, "RiskSentinel")
        self.assertIn("风险哨兵", risk.selected_agent_name)
        self.assertIn("风险", risk.narrative.quote)
        self.assertEqual(arbiter.selected_agent_id, "ChiefArbiter")
        self.assertIn("首席仲裁者", arbiter.selected_agent_name)
        self.assertIn("仲裁", arbiter.narrative.quote)
        self.assertIn("动量", momentum.narrative.quote)
        self.assertIn("谨慎", guardian.narrative.quote)
        self.assertEqual(model.selected_agent_id, "TraderAgent")

    def test_window_agent_selector_updates_ui_without_network_or_buttons(self) -> None:
        with _patched_window():
            window = MissionControlWindow(refresh_ms=60000)
            try:
                window.refresh()
                window.page.select_agent("RiskSentinel")
                self.app.processEvents()
                texts = "\n".join(_label_texts(window))
                self.assertIn("风险哨兵", texts)
                self.assertIn("只读", texts)
                self.assertEqual(window.findChildren(QPushButton), [])
                for forbidden in ["POST /events", "/execute", "/orders", "/trade", "OKX下单", "执行交易", "批准交易"]:
                    self.assertNotIn(forbidden, texts)
            finally:
                window.close()

    def test_missing_agent_data_falls_back_without_crash(self) -> None:
        model = MissionControlViewModel.from_snapshot(MissionControlSnapshot()).with_selected_agent("UnknownAgent")
        self.assertEqual(model.selected_agent_id, "TraderAgent")
        self.assertTrue(model.episodes)


class FakeReader:
    def snapshot(self) -> MissionControlSnapshot:
        return MissionControlSnapshot()


class FakeReplayAdapter:
    def overlay(self) -> Any:
        from trading_system.mission_control.v4_events.types import V4MissionOverlay

        return V4MissionOverlay.missing("agent switching test")


class FakeLiveObservationSession:
    enabled = False

    def stop(self) -> None:
        return None


def _patched_window():
    return patch.multiple(
        "trading_system.mission_control.window",
        MissionControlReader=lambda: FakeReader(),
        V4ReplayAdapter=lambda: FakeReplayAdapter(),
        ReadOnlyV4LiveObservationSession=lambda: FakeLiveObservationSession(),
    )


def _label_texts(widget: Any) -> list[str]:
    from PySide6.QtWidgets import QLabel

    return [label.text() for label in widget.findChildren(QLabel)]


if __name__ == "__main__":
    unittest.main()

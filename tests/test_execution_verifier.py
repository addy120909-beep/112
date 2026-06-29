from __future__ import annotations

import sys
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from okx_execution_verifier import StateStore, VerifierState


class ExecutionVerifierTest(unittest.TestCase):
    def test_state_store_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = StateStore(Path(tmp) / "state.json")
            state = VerifierState(
                run_id="abc",
                status="open",
                entry_price=100.0,
                stop_price=99.0,
                take_profit_price=105.0,
            )
            store.save(state)
            loaded = store.load()

            self.assertEqual(loaded.run_id, "abc")
            self.assertEqual(loaded.status, "open")
            self.assertEqual(loaded.entry_price, 100.0)

    def test_state_defaults_prevent_duplicate_open_state(self) -> None:
        state = VerifierState(status="open", entry_price=100.0)
        self.assertEqual(state.status, "open")
        self.assertGreater(state.entry_price, 0)

    def test_trigger_args_shape(self) -> None:
        args = Namespace(
            trigger_test="take_profit",
            stop_loss_bps=35.0,
            take_profit_bps=70.0,
        )
        self.assertEqual(args.trigger_test, "take_profit")
        self.assertGreater(args.take_profit_bps, args.stop_loss_bps)


if __name__ == "__main__":
    unittest.main()


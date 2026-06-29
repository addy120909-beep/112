from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class RuntimeStateReader:
    def __init__(self, state_path: Path) -> None:
        self.state_path = state_path

    def read(self) -> dict[str, Any]:
        if not self.state_path.exists():
            return {}
        return json.loads(self.state_path.read_text(encoding="utf-8"))


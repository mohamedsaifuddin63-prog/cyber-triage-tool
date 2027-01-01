"""Per-account display preferences stored as JSON next to the demo account database."""
from __future__ import annotations

import json
from pathlib import Path

DEFAULTS = {
    "theme": "Steel Teal & Coral", "density": "Comfortable", "date_format": "YYYY-MM-DD",
    "report_format": "PDF", "paper": "A4", "reduce_motion": False, "page_transitions": True,
    "sidebar_collapsed": False,
}
DATE_FORMATS = {"YYYY-MM-DD": "%Y-%m-%d", "DD/MM/YYYY": "%d/%m/%Y", "DD Mon YYYY": "%d %b %Y", "MM/DD/YYYY": "%m/%d/%Y"}


class Preferences:
    def __init__(self, path: Path | None, username: str):
        self.path, self.username = path, username
        self.values = dict(DEFAULTS)
        saved = self._read().get(username, {})
        if isinstance(saved, dict):
            self.values.update({k: v for k, v in saved.items() if k in DEFAULTS and type(v) is type(DEFAULTS[k])})

    def _read(self) -> dict:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (AttributeError, OSError, ValueError):
            return {}
        return data if isinstance(data, dict) else {}

    def __getitem__(self, key: str):
        return self.values[key]

    def update(self, **changes) -> bool:
        """Apply changes; returns False if they could not be written to disk."""
        self.values.update(changes)
        if self.path is None:
            return True
        data = self._read()
        data[self.username] = self.values
        try:
            self.path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        except OSError:
            return False
        return True

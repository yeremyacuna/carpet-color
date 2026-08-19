from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.core.icon_generator import normalize_hex_color


APP_NAME = "Carpet Color"
STATE_VERSION = 1
DEFAULT_MAX_HISTORY = 20
DEFAULT_MAX_RECENT_COLORS = 10


@dataclass
class HistoryEntry:
    path: str
    name: str
    color: str
    icon_type: str
    updated_at: str


@dataclass
class AppSettings:
    appearance_mode: str = "dark"
    ui_scale: str = "100%"
    enable_drag_drop: bool = True
    remember_history: bool = True
    max_history_items: int = DEFAULT_MAX_HISTORY
    language: str = "es"


class AppState:
    """Small JSON-backed state store for preferences and non-sensitive history."""

    def __init__(self, state_path: Path | None = None):
        self.state_path = state_path or self.default_state_path()
        self.settings = AppSettings()
        self.history: list[HistoryEntry] = []
        self.recent_colors: list[str] = []
        self.load()

    @staticmethod
    def default_state_path() -> Path:
        root = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA")
        base_dir = Path(root) if root else Path.home() / "AppData" / "Local"
        return base_dir / APP_NAME / "state.json"

    def load(self) -> None:
        if not self.state_path.exists():
            return

        try:
            data = json.loads(self.state_path.read_text(encoding="utf-8"))
            settings = data.get("settings", {})
            self.settings = AppSettings(
                appearance_mode=settings.get("appearance_mode", self.settings.appearance_mode),
                ui_scale=settings.get("ui_scale", self.settings.ui_scale),
                enable_drag_drop=bool(settings.get("enable_drag_drop", self.settings.enable_drag_drop)),
                remember_history=bool(settings.get("remember_history", self.settings.remember_history)),
                max_history_items=int(settings.get("max_history_items", self.settings.max_history_items)),
                language=settings.get("language", self.settings.language),
            )
            self.history = [
                HistoryEntry(**item)
                for item in data.get("history", [])
                if self._valid_history_item(item)
            ]
            self.recent_colors = [
                normalize_hex_color(color)
                for color in data.get("recent_colors", [])
                if isinstance(color, str)
            ][:DEFAULT_MAX_RECENT_COLORS]
        except (OSError, json.JSONDecodeError, TypeError, ValueError):
            self.settings = AppSettings()
            self.history = []
            self.recent_colors = []

    def save(self) -> None:
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "version": STATE_VERSION,
            "settings": asdict(self.settings),
            "history": [asdict(item) for item in self.history[: self.settings.max_history_items]],
            "recent_colors": self.recent_colors[:DEFAULT_MAX_RECENT_COLORS],
        }
        self.state_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    def record_color_application(self, folder_path: Path, color: str, icon_type: str = "generated_color") -> None:
        normalized = normalize_hex_color(color)
        self.add_recent_color(normalized)

        if self.settings.remember_history:
            entry = HistoryEntry(
                path=str(folder_path),
                name=folder_path.name or str(folder_path),
                color=normalized,
                icon_type=icon_type,
                updated_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
            )
            self.history = [item for item in self.history if item.path.lower() != entry.path.lower()]
            self.history.insert(0, entry)
            self.history = self.history[: self.settings.max_history_items]

        self.save()

    def add_recent_color(self, color: str) -> None:
        normalized = normalize_hex_color(color)
        self.recent_colors = [item for item in self.recent_colors if item != normalized]
        self.recent_colors.insert(0, normalized)
        self.recent_colors = self.recent_colors[:DEFAULT_MAX_RECENT_COLORS]

    def clear_history(self) -> None:
        self.history = []
        self.save()

    @staticmethod
    def _valid_history_item(item: Any) -> bool:
        if not isinstance(item, dict):
            return False
        return all(isinstance(item.get(key), str) for key in ("path", "name", "color", "icon_type", "updated_at"))

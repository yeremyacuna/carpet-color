from __future__ import annotations

import json
import os
import tempfile
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

from src.core.icon_generator import IconGenerationError, normalize_hex_color


APP_NAME = "Carpet Color"
STATE_VERSION = 1
DEFAULT_MAX_HISTORY = 20
DEFAULT_MAX_RECENT_COLORS = 10
THEME_OPTIONS = ("light", "dark", "system")
SCALE_OPTIONS = ("90%", "100%", "110%", "125%")


@dataclass
class HistoryEntry:
    path: str
    name: str
    color: str
    icon_type: str
    updated_at: str


@dataclass
class AppSettings:
    language: str = "en"
    collapsed: bool = False
    reduced_motion: bool = False
    appearance_mode: str = "dark"
    ui_scale: str = "100%"
    enable_drag_drop: bool = True
    remember_history: bool = True
    max_history_items: int = DEFAULT_MAX_HISTORY


class AppState:
    """Local UI preferences, recent colors, and optional folder history."""

    def __init__(self, state_path: Path | None = None):
        self.state_path = state_path or self.default_state_path()
        self.settings = AppSettings()
        self.history: list[HistoryEntry] = []
        self.recent_colors: list[str] = []
        self.favorites: dict[str, str] = {}
        self.load()

    @staticmethod
    def default_state_path() -> Path:
        root = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA")
        return (Path(root) if root else Path.home() / "AppData" / "Local") / APP_NAME / "state.json"

    def load(self) -> None:
        self.history.clear()
        self.recent_colors.clear()
        self.favorites.clear()
        try:
            data = json.loads(self.state_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        if not isinstance(data, dict):
            return
        settings = data.get("settings")
        if isinstance(settings, dict):
            for key, options in (("language", ("en", "es")), ("appearance_mode", THEME_OPTIONS), ("ui_scale", SCALE_OPTIONS),
                                 ("max_history_items", (10, 20, 30, 50))):
                value = settings.get(key)
                if value in options:
                    setattr(self.settings, key, value)
            for option in ("enable_drag_drop", "remember_history", "collapsed", "reduced_motion"):
                value = settings.get(option)
                if isinstance(value, bool):
                    setattr(self.settings, option, value)
        history = data.get("history")
        if isinstance(history, list):
            for entry in history:
                if len(self.history) >= self.settings.max_history_items:
                    break
                if isinstance(entry, dict) and all(
                    isinstance(entry.get(key), str) for key in HistoryEntry.__dataclass_fields__
                ):
                    try:
                        color = normalize_hex_color(entry["color"])
                    except IconGenerationError:
                        continue
                    if any(os.path.normcase(os.path.normpath(item.path)) ==
                           os.path.normcase(os.path.normpath(entry["path"])) for item in self.history):
                        continue
                    self.history.append(HistoryEntry(entry["path"], entry["name"], color,
                                                     entry["icon_type"], entry["updated_at"]))
        favorites = data.get("favorites")
        if isinstance(favorites, dict):
            for key, name in favorites.items():
                if isinstance(name, str) and name.strip():
                    try:
                        self.favorites[normalize_hex_color(key)] = name.strip()[:40]
                    except IconGenerationError:
                        continue
        colors = data.get("recent_colors")
        if isinstance(colors, list):
            for value in colors:
                if len(self.recent_colors) >= DEFAULT_MAX_RECENT_COLORS:
                    break
                if isinstance(value, str):
                    try:
                        color = normalize_hex_color(value)
                    except IconGenerationError:
                        continue
                    if color not in self.recent_colors:
                        self.recent_colors.append(color)

    def save(self) -> None:
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "favorites": self.favorites,
            "version": STATE_VERSION, "settings": asdict(self.settings),
            "history": [asdict(item) for item in self.history[:self.settings.max_history_items]],
            "recent_colors": self.recent_colors[:DEFAULT_MAX_RECENT_COLORS],
        }
        fd, name = tempfile.mkstemp(prefix="state-", suffix=".tmp", dir=self.state_path.parent)
        temporary = Path(name)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as output:
                json.dump(payload, output, indent=2, ensure_ascii=False)
            temporary.replace(self.state_path)
        finally:
            temporary.unlink(missing_ok=True)

    def record_color_application(self, folder_path: Path, color: str, icon_type: str = "generated_color") -> None:
        color = normalize_hex_color(color)
        if icon_type == "generated_color":
            self.recent_colors = [color, *(entry for entry in self.recent_colors if entry != color)]
            self.recent_colors = self.recent_colors[:DEFAULT_MAX_RECENT_COLORS]
        if self.settings.remember_history:
            path = str(folder_path)
            entry = HistoryEntry(path, folder_path.name or path, color, icon_type,
                                 datetime.now(timezone.utc).isoformat(timespec="seconds"))
            key = os.path.normcase(os.path.normpath(path))
            previous = [item for item in self.history if os.path.normcase(os.path.normpath(item.path)) != key]
            self.history = [entry, *previous][:self.settings.max_history_items]
        self.save()

    def set_favorite(self, color, name):
        color = normalize_hex_color(color)
        if name is None:
            self.favorites.pop(color, None)
        elif name.strip():
            self.favorites[color] = name.strip()[:40]
        self.save()

    def clear_history(self):
        self.history.clear()
        self.recent_colors.clear()
        self.save()

    def renamed(self, source, destination):
        self.history = [item for item in self.history if Path(item.path) != destination]
        for item in self.history:
            if Path(item.path).is_relative_to(source):
                path = destination / Path(item.path).relative_to(source)
                item.path, item.name = str(path), path.name
        self.save()

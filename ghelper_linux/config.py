"""Persistent JSON configuration manager modeled after G-Helper's AppConfig.cs."""

from __future__ import annotations

import json
import os
import re
import shutil
import threading
from pathlib import Path
from typing import Any


_KV_REGEX = re.compile(
    r'"((?:\\.|[^"\\])*)"\s*:\s*("(?:\\.|[^"\\])*"|-?\d+(?:\.\d+)?|true|false|null)'
)


def default_config_dir() -> Path:
    xdg = os.environ.get("XDG_CONFIG_HOME")
    base = Path(xdg) if xdg else Path.home() / ".config"
    return base / "ghelper"


class AppConfig:
    """Thread-safe configuration store with atomic writes and backup recovery."""

    def __init__(self, config_path: Path | None = None) -> None:
        if config_path is None:
            portable = Path.cwd() / "config.json"
            if portable.exists():
                self.config_path = portable
            else:
                self.config_path = default_config_dir() / "config.json"
        else:
            self.config_path = Path(config_path)

        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._data: dict[str, Any] = {}
        self._load()

    def _load(self) -> None:
        bak_path = self.config_path.with_suffix(".json.bak")
        if self._try_load(self.config_path):
            return
        if self._try_recover(self.config_path):
            return
        if self._try_load(bak_path):
            return
        self._data = {
            "performance_mode": 0,  # 0=Balanced, 1=Turbo, 2=Silent
            "charge_limit": 80,
            "ui_mode": "dark",
            "language": "",
            "optimized_gpu": 0,
            "screen_auto": 0,
            "keyboard_brightness": 1,
            "aura_mode": 0,
            "aura_color": "#ffffff",
            "aura_speed": 1,
        }
        self.save()

    def _try_load(self, path: Path) -> bool:
        if not path.exists():
            return False
        try:
            raw = path.read_text(encoding="utf-8")
            loaded = json.loads(raw)
            if isinstance(loaded, dict):
                self._data = loaded
                return True
        except Exception:
            pass
        return False

    def _try_recover(self, path: Path) -> bool:
        if not path.exists():
            return False
        try:
            raw = path.read_text(encoding="utf-8")
            pairs = {f'"{m.group(1)}"': m.group(2) for m in _KV_REGEX.finditer(raw)}
            if not pairs:
                return False
            rebuilt = "{" + ",".join(f"{k}:{v}" for k, v in pairs.items()) + "}"
            loaded = json.loads(rebuilt)
            if isinstance(loaded, dict):
                self._data = loaded
                return True
        except Exception:
            pass
        return False

    def save(self) -> None:
        with self._lock:
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
            tmp_path = self.config_path.with_suffix(".json.tmp")
            bak_path = self.config_path.with_suffix(".json.bak")
            payload = json.dumps(self._data, indent=2, ensure_ascii=False)
            with open(tmp_path, "w", encoding="utf-8") as fh:
                fh.write(payload)
                fh.flush()
                os.fsync(fh.fileno())
            if self.config_path.exists():
                shutil.copy2(self.config_path, bak_path)
            os.replace(tmp_path, self.config_path)

    def get(self, key: str, default: Any = None) -> Any:
        with self._lock:
            return self._data.get(key, default)

    def get_int(self, key: str, default: int = -1) -> int:
        val = self.get(key, default)
        try:
            return int(val)
        except (TypeError, ValueError):
            return default

    def get_bool(self, key: str, default: bool = False) -> bool:
        val = self.get(key, default)
        if isinstance(val, bool):
            return val
        if isinstance(val, (int, float)):
            return int(val) != 0
        if isinstance(val, str):
            return val.strip().lower() in ("1", "true", "yes", "on")
        return default

    def get_string(self, key: str, default: str = "") -> str:
        val = self.get(key, default)
        return str(val) if val is not None else default

    def set(self, key: str, value: Any, save_now: bool = True) -> None:
        with self._lock:
            self._data[key] = value
        if save_now:
            self.save()

    def get_mode_key(self, name: str, mode: int | None = None) -> str:
        m = self.get_int("performance_mode", 0) if mode is None else mode
        return f"{name}_{m}"

    def get_mode_int(self, name: str, default: int = -1, mode: int | None = None) -> int:
        return self.get_int(self.get_mode_key(name, mode), default)

    def set_mode(self, name: str, value: Any, mode: int | None = None) -> None:
        self.set(self.get_mode_key(name, mode), value)

    def get_fan_curve(self, mode: int, fan: str) -> list[tuple[int, int]] | None:
        raw = self.get(f"fan_profile_{mode}_{fan}")
        if not isinstance(raw, list) or len(raw) < 2:
            return None
        points: list[tuple[int, int]] = []
        for item in raw:
            if isinstance(item, (list, tuple)) and len(item) == 2:
                points.append((int(item[0]), int(item[1])))
        return points if len(points) >= 2 else None

    def set_fan_curve(self, mode: int, fan: str, points: list[tuple[int, int]]) -> None:
        self.set(f"fan_profile_{mode}_{fan}", [[int(t), int(p)] for t, p in points])

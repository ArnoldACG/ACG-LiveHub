"""Gestor de cronómetro extensible (Subathon Timer).

Cuenta regresiva persistente en SQLite que suma tiempo automáticamente
ante donaciones/regalos/subs/bits de TikTok, Twitch y Kick.
"""

import json
import logging
from typing import Optional

from PySide6.QtCore import QObject, Signal, QTimer

logger = logging.getLogger(__name__)

SETTINGS_KEY = "timer_config"

DEFAULT_RULES = {
    "tiktok": {
        "enabled": True,
        "seconds_per_gift": 15,
        "seconds_per_follow": 0,
    },
    "twitch": {
        "enabled": True,
        "seconds_per_sub": 60,
        "seconds_per_100_bits": 30,
        "seconds_per_follow": 0,
    },
    "kick": {
        "enabled": True,
        "seconds_per_sub": 180,
        "seconds_per_gift": 180,
        "seconds_per_follow": 0,
    },
}

DEFAULT_CONFIG = {
    "remaining_seconds": 3600,
    "initial_seconds": 3600,
    "max_seconds": 43200,  # 12 horas
    "enabled": True,
    "platform_rules": DEFAULT_RULES,
}


def format_seconds(total: int) -> str:
    total = max(0, int(total))
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


class TimerManager(QObject):
    """Cronómetro extensible multi-plataforma con persistencia en SQLite."""

    time_updated = Signal(dict)

    def __init__(self, database=None, parent=None):
        super().__init__(parent)
        self.database = database
        self._config = dict(DEFAULT_CONFIG)
        self._remaining: int = DEFAULT_CONFIG["remaining_seconds"]
        self._running: bool = False
        self._ticks_since_save: int = 0
        self._last_add: int = 0
        self._last_reason: str = ""

        self._load_from_db()

        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._on_tick)

    # --- Persistencia ---

    def _load_from_db(self):
        self._config = dict(DEFAULT_CONFIG)
        self._config["platform_rules"] = {p: dict(r) for p, r in DEFAULT_RULES.items()}
        if self.database is None:
            return
        try:
            raw = self.database.get_setting(SETTINGS_KEY)
            if raw:
                saved = json.loads(raw)
                if isinstance(saved, dict):
                    for k in ("remaining_seconds", "initial_seconds", "max_seconds", "enabled"):
                        if k in saved:
                            self._config[k] = saved[k]
                    saved_rules = saved.get("platform_rules")
                    if isinstance(saved_rules, dict):
                        for p, defaults in DEFAULT_RULES.items():
                            merged = dict(defaults)
                            if isinstance(saved_rules.get(p), dict):
                                merged.update(saved_rules[p])
                            self._config["platform_rules"][p] = merged
            self._remaining = max(0, int(self._config.get("remaining_seconds", 3600)))
        except Exception as e:
            logger.error("Error cargando timer_config: %s", e)

    def _save_to_db(self):
        if self.database is None:
            return
        try:
            self._config["remaining_seconds"] = int(self._remaining)
            self.database.set_setting(SETTINGS_KEY, json.dumps(self._config))
        except Exception as e:
            logger.error("Error guardando timer_config: %s", e)

    # --- Configuración ---

    def get_config(self) -> dict:
        cfg = dict(self._config)
        cfg["platform_rules"] = {p: dict(r) for p, r in self._config.get("platform_rules", {}).items()}
        cfg["remaining_seconds"] = self._remaining
        cfg["running"] = self._running
        return cfg

    def get_platform_rules(self, platform: str) -> dict:
        p = (platform or "").lower()
        return dict(self._config.get("platform_rules", {}).get(p, {}))

    def update_config(self, **kwargs):
        if "platform_rules" in kwargs and isinstance(kwargs["platform_rules"], dict):
            current = self._config.setdefault("platform_rules", {p: dict(r) for p, r in DEFAULT_RULES.items()})
            for p, vals in kwargs.pop("platform_rules").items():
                if isinstance(vals, dict):
                    current.setdefault(p, {}).update(vals)
        self._config.update(kwargs)
        self._save_to_db()
        self._emit_update()

    def get_state(self) -> dict:
        return {
            "type": "timer_update",
            "remaining": int(self._remaining),
            "formatted": format_seconds(self._remaining),
            "running": self._running,
            "last_add": self._last_add,
            "last_reason": self._last_reason,
        }

    # --- Controles ---

    def start(self):
        if self._running or self._remaining <= 0:
            return
        self._running = True
        self._timer.start()
        self._emit_update()

    def pause(self):
        if not self._running:
            return
        self._running = False
        self._timer.stop()
        self._save_to_db()
        self._emit_update()

    def reset(self, seconds: Optional[int] = None):
        self._running = False
        self._timer.stop()
        if seconds is not None:
            self._config["initial_seconds"] = max(0, int(seconds))
        self._remaining = max(0, int(self._config.get("initial_seconds", 3600)))
        self._last_add = 0
        self._last_reason = ""
        self._save_to_db()
        self._emit_update()

    def add_seconds(self, seconds: int, reason: str = ""):
        max_s = int(self._config.get("max_seconds", 43200))
        new_val = self._remaining + int(seconds)
        if max_s > 0:
            new_val = min(new_val, max_s)
        new_val = max(0, new_val)
        delta = new_val - self._remaining
        self._remaining = new_val
        if delta != 0:
            self._last_add = delta
            self._last_reason = reason
        self._save_to_db()
        self._emit_update()

    # --- Eventos ---

    def on_event(self, event: dict):
        if not self._config.get("enabled", True):
            return
        platform = (event.get("platform") or "").lower()
        rules = self._config.get("platform_rules", {}).get(platform)
        if not rules or not rules.get("enabled", True):
            return

        ev_type = event.get("type", "")
        username = event.get("username") or "Alguien"
        add = 0
        reason = ""

        if ev_type == "gift":
            per = int(rules.get("seconds_per_gift", 0))
            count = max(1, int(event.get("gift_count") or 1))
            if per > 0:
                add = per * count
                reason = f"[{platform.upper()}] {username} (regalo x{count})"
        elif ev_type == "subscription":
            per = int(rules.get("seconds_per_sub", 0))
            if per > 0:
                add = per
                reason = f"[{platform.upper()}] {username} (sub)"
        elif ev_type == "cheer":
            per_100 = int(rules.get("seconds_per_100_bits", 0))
            bits = int(event.get("gift_count") or 0)
            if per_100 > 0 and bits > 0:
                add = int((bits / 100.0) * per_100)
                reason = f"[{platform.upper()}] {username} ({bits} bits)"
        elif ev_type == "follower":
            per = int(rules.get("seconds_per_follow", 0))
            if per > 0:
                add = per
                reason = f"[{platform.upper()}] {username} (follow)"

        if add > 0:
            self.add_seconds(add, reason=reason)

    # --- Tick interno ---

    def _on_tick(self):
        if not self._running:
            return
        if self._remaining > 0:
            self._remaining -= 1
            self._last_add = 0
            self._ticks_since_save += 1
            if self._ticks_since_save >= 5:
                self._ticks_since_save = 0
                self._save_to_db()
            self._emit_update()
        else:
            self._running = False
            self._timer.stop()
            self._save_to_db()
            self._emit_update()

    def _emit_update(self):
        self.time_updated.emit(self.get_state())

    def shutdown(self):
        self._timer.stop()
        self._running = False
        self._save_to_db()

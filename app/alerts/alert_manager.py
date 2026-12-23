"""Gestor de alertas: recibe eventos y ejecuta alertas configuradas.

Cuando llega un evento (follow, gift, like, share), el AlertManager:
1. Busca la configuración de alerta para ese tipo de evento
2. Si hay sonido configurado, lo reproduce
3. Si no hay sonido configurado, usa el sonido "bip.wav" por defecto
4. Registra el evento en el historial (Fase 11)

La voz NO se usa en alertas (solo en comentarios vía TtsManager).
"""

from PySide6.QtCore import QObject, Signal


class AlertManager(QObject):
    """Orquestador de alertas."""

    alert_triggered = Signal(dict)

    def __init__(self, sound_manager=None, database=None, parent=None):
        super().__init__(parent)
        self.sound_manager = sound_manager
        self.database = database

        self._configs: dict[str, dict] = {}
        self._load_configs()

        # Cooldown para likes
        self._like_cooldown = 2.0
        self._last_like_time = 0.0

    def _load_configs(self):
        if self.database is None:
            return
        try:
            configs = self.database.get_all_alert_configs()
            for cfg in configs:
                self._configs[cfg["event_type"]] = cfg
        except Exception as e:
            print(f"[AlertManager] error cargando configs: {e}")

    def get_config(self, event_type: str) -> dict:
        if event_type in self._configs:
            return self._configs[event_type]
        return {
            "event_type": event_type,
            "enabled": 0,
            "sound_file": None,
            "volume": 1.0,
            "duration": 3.0,
            "priority": 0,
        }

    def set_config(self, event_type: str, **kwargs):
        if self.database is None:
            return
        try:
            self.database.save_alert_config(event_type, **kwargs)
            cfg = self.get_config(event_type)
            cfg.update(kwargs)
            self._configs[event_type] = cfg
        except Exception as e:
            print(f"[AlertManager] error guardando config: {e}")

    # --- Recibir eventos ---

    def on_event(self, event: dict):
        ev_type = event.get("type", "")
        if ev_type not in ("follower", "gift", "like", "share", "subscription", "raid", "cheer"):
            return

        cfg = self.get_config(ev_type)

        # Sonido: si no hay configurado, usar bip.wav por defecto
        sound_file = cfg.get("sound_file") or "bip.wav"

        # Cooldown para likes
        if ev_type == "like":
            import time
            now = time.time()
            if now - self._last_like_time < self._like_cooldown:
                return
            self._last_like_time = now

        # Sonido
        if self.sound_manager:
            self.sound_manager.play(sound_file, volume=cfg.get("volume", 1.0))

        self.alert_triggered.emit(event)
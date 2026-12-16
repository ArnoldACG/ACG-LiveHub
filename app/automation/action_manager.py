"""Gestor de acciones seguras para automatizaciones.

Las acciones son operaciones permitidas que una regla puede ejecutar.
No se ejecuta código arbitrario: solo acciones de esta lista.
"""

from typing import Any

from app.alerts.sound_manager import SoundManager
from app.tts.tts_manager import TtsManager


# Lista segura de tipos de acción permitidas
ALLOWED_ACTIONS = [
    "play_sound",        # params: sound_file
    "play_voice",        # params: text
    "trigger_alert",     # params: event_type
    "log_event",         # params: message
]


class ActionManager:
    """Ejecutor de acciones seguras."""

    def __init__(self, tts_manager=None, sound_manager=None, alert_manager=None):
        self.tts_manager = tts_manager
        self.sound_manager = sound_manager
        self.alert_manager = alert_manager

    def execute(self, action: dict, event: dict) -> bool:
        """Ejecuta una acción. Devuelve True si se ejecutó."""
        action_type = action.get("type", "")
        if action_type not in ALLOWED_ACTIONS:
            print(f"[ActionManager] acción no permitida: {action_type}")
            return False

        try:
            params = action.get("params", {})
            if action_type == "play_sound":
                return self._play_sound(params, event)
            elif action_type == "play_voice":
                return self._play_voice(params, event)
            elif action_type == "trigger_alert":
                return self._trigger_alert(params, event)
            elif action_type == "log_event":
                return self._log_event(params, event)
        except Exception as e:
            print(f"[ActionManager] error ejecutando {action_type}: {e}")
            return False

    def _render(self, text: str, event: dict) -> str:
        """Renderiza variables del evento en un texto."""
        if not text:
            return ""
        variables = {
            "username": event.get("username", "") or "",
            "message": event.get("message", "") or "",
            "gift_name": event.get("gift_name", "") or "",
            "gift_count": event.get("gift_count", 1) or 1,
            "likes_count": event.get("likes_count", 1) or 1,
        }
        for k, v in variables.items():
            text = text.replace("{" + k + "}", str(v))
        return text.strip()

    def _play_sound(self, params: dict, event: dict) -> bool:
        if not self.sound_manager:
            return False
        sound_file = params.get("sound_file")
        if not sound_file:
            return False
        volume = params.get("volume", 1.0)
        return self.sound_manager.play(sound_file, volume=volume)

    def _play_voice(self, params: dict, event: dict) -> bool:
        if not self.tts_manager:
            return False
        text = params.get("text", "")
        if not text:
            return False
        text = self._render(text, event)
        if not text:
            return False
        from app.tts.tts_queue import QueueItem
        item = QueueItem(
            text=text,
            username=event.get("username", ""),
            priority=params.get("priority", 0),
            event=event,
        )
        self.tts_manager.queue.enqueue(item)
        self.tts_manager.queue_size_changed.emit(self.tts_manager.queue.size())
        return True

    def _trigger_alert(self, params: dict, event: dict) -> bool:
        if not self.alert_manager:
            return False
        # Disparar alerta con el tipo configurado
        ev_type = params.get("event_type") or event.get("type", "")
        if ev_type in ("follower", "gift", "like", "share"):
            # Llamar al alert_manager como si fuera un evento de ese tipo
            fake_event = dict(event)
            fake_event["type"] = ev_type
            self.alert_manager.on_event(fake_event)
            return True
        return False

    def _log_event(self, params: dict, event: dict) -> bool:
        message = params.get("message", "evento")
        message = self._render(message, event)
        print(f"[ActionManager] LOG: {message}")
        return True
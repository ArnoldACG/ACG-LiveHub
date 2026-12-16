"""Gestor de estadísticas en vivo (en memoria) + metadatos de sesión en SQLite.

Contadores en memoria por sesión. Se guardan al cerrar la sesión en SQLite.
"""

from PySide6.QtCore import QObject, Signal


MAX_EVENTS = 500


class StatsManager(QObject):
    """Gestor de estadísticas."""

    stats_changed = Signal(dict)         # contadores actuales
    events_changed = Signal(list)        # últimos eventos

    def __init__(self, database=None, parent=None):
        super().__init__(parent)
        self.database = database
        self._counters = {
            "comments": 0,
            "likes": 0,
            "gifts": 0,
            "followers": 0,
            "shares": 0,
            "total": 0,
        }
        self._recent_events: list[dict] = []
        self._current_session_id: int | None = None
        self._current_streamer: str = ""

    def start_session(self, streamer_username: str = ""):
        """Inicia una nueva sesión."""
        self._current_streamer = streamer_username or ""
        self._counters = {k: 0 for k in self._counters}
        self._recent_events = []
        if self.database:
            try:
                self._current_session_id = self.database.create_session(self._current_streamer)
            except Exception as e:
                print(f"[StatsManager] error creando sesión: {e}")
        self.stats_changed.emit(self._counters)
        self.events_changed.emit(self._recent_events)

    def end_session(self):
        """Finaliza la sesión actual y guarda los contadores en SQLite."""
        if self.database and self._current_session_id:
            try:
                self.database.end_session(self._current_session_id, self._counters)
            except Exception as e:
                print(f"[StatsManager] error cerrando sesión: {e}")
        self._current_session_id = None
        self._current_streamer = ""

    def on_event(self, event: dict):
        """Procesa un evento del provider."""
        ev_type = event.get("type", "")
        if ev_type == "comment":
            self._counters["comments"] += 1
        elif ev_type == "like":
            self._counters["likes"] += 1
        elif ev_type == "gift":
            self._counters["gifts"] += 1
        elif ev_type == "follower":
            self._counters["followers"] += 1
        elif ev_type == "share":
            self._counters["shares"] += 1
        self._counters["total"] += 1

        # Guardar en la lista de eventos recientes
        self._recent_events.append(event)
        if len(self._recent_events) > MAX_EVENTS:
            self._recent_events = self._recent_events[-MAX_EVENTS:]

        self.stats_changed.emit(self._counters)
        self.events_changed.emit(self._recent_events)

    def get_counters(self) -> dict:
        return dict(self._counters)

    def get_recent_events(self) -> list[dict]:
        return list(self._recent_events)

    def get_sessions(self, limit: int = 50) -> list[dict]:
        if not self.database:
            return []
        return self.database.get_sessions(limit)

    def clear_history(self):
        """Borra los metadatos de sesiones anteriores."""
        if self.database:
            self.database.clear_sessions()
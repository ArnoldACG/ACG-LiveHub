"""Cola inteligente para TTS.

Características:
- Límite de tamaño con descarte de mensajes viejos
- Prioridades (VIP > normal > bajo)
- Expiración por antigüedad
- Modo ráfaga si la cola está saturada
- Pausa / reanudar / vaciar
- Modo whitelist (solo leer usuarios seleccionados)
- Tiempo entre mensajes
- Contador de mensajes omitidos
"""

import time
import threading
from collections import deque
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class QueueItem:
    """Elemento en la cola TTS."""
    text: str
    username: str = ""
    priority: int = 0
    timestamp: float = field(default_factory=time.time)
    event: Optional[dict] = None
    voice_config: Optional[dict] = None


class TtsQueue:
    """Cola inteligente de mensajes para TTS."""

    def __init__(self, max_size: int = 10, expire_seconds: float = 15.0,
                 burst_threshold: int = 5, min_interval: float = 0.5):
        self._queue: deque[QueueItem] = deque()
        self._lock = threading.Lock()
        self._paused = False
        self._max_size = max_size
        self._expire_seconds = expire_seconds
        self._burst_threshold = burst_threshold
        self._min_interval = min_interval

        # Whitelist
        self._whitelist_enabled = False
        self._whitelist_users: set[str] = set()

        # Estadísticas
        self._dropped_count = 0
        self._expired_count = 0
        self._filtered_count = 0

        # Control de tiempo entre mensajes
        self._last_dequeue_time = 0.0

    # --- Configuración ---

    def set_max_size(self, size: int):
        with self._lock:
            self._max_size = max(1, size)

    def set_expire_seconds(self, seconds: float):
        with self._lock:
            self._expire_seconds = max(1.0, seconds)

    def set_burst_threshold(self, threshold: int):
        with self._lock:
            self._burst_threshold = max(1, threshold)

    def set_min_interval(self, interval: float):
        with self._lock:
            self._min_interval = max(0.0, interval)

    def set_whitelist_enabled(self, enabled: bool):
        with self._lock:
            self._whitelist_enabled = enabled

    def set_whitelist_users(self, users: list[str]):
        with self._lock:
            self._whitelist_users = set(u.lower() for u in users)

    def get_stats(self) -> dict:
        with self._lock:
            return {
                "queued": len(self._queue),
                "dropped": self._dropped_count,
                "expired": self._expired_count,
                "filtered": self._filtered_count,
            }

    def reset_stats(self):
        with self._lock:
            self._dropped_count = 0
            self._expired_count = 0
            self._filtered_count = 0

    # --- Operaciones principales ---

    def enqueue(self, item: QueueItem) -> bool:
        """Añade un elemento. Devuelve True si se encoló, False si se descartó."""
        with self._lock:
            # Modo whitelist: ignorar usuarios no autorizados
            if self._whitelist_enabled and item.username.lower() not in self._whitelist_users:
                self._filtered_count += 1
                return False

            # Descartar expirados
            self._drop_expired_locked()

            # Si está llena, descartar el de menor prioridad
            while len(self._queue) >= self._max_size:
                min_idx = min(
                    range(len(self._queue)),
                    key=lambda i: (self._queue[i].priority, self._queue[i].timestamp),
                )
                if item.priority >= self._queue[min_idx].priority:
                    del self._queue[min_idx]
                    self._dropped_count += 1
                else:
                    self._dropped_count += 1
                    return False

            # Insertar respetando prioridad
            inserted = False
            for i, existing in enumerate(self._queue):
                if item.priority > existing.priority:
                    self._queue.insert(i, item)
                    inserted = True
                    break
            if not inserted:
                self._queue.append(item)

            return True

    def dequeue(self) -> Optional[QueueItem]:
        """Saca el siguiente elemento. Respeta min_interval entre dequeue."""
        with self._lock:
            self._drop_expired_locked()
            if not self._queue or self._paused:
                return None

            # Respetar tiempo mínimo entre mensajes
            now = time.time()
            if (now - self._last_dequeue_time) < self._min_interval:
                return None

            # Modo ráfaga
            if len(self._queue) > self._burst_threshold:
                keep = list(self._queue)[-self._burst_threshold:]
                self._dropped_count += len(self._queue) - len(keep)
                self._queue.clear()
                self._queue.extend(keep)

            item = self._queue.popleft()
            self._last_dequeue_time = now
            return item

    def clear(self) -> None:
        with self._lock:
            self._queue.clear()

    def pause(self) -> None:
        with self._lock:
            self._paused = True

    def resume(self) -> None:
        with self._lock:
            self._paused = False

    def is_paused(self) -> bool:
        with self._lock:
            return self._paused

    def size(self) -> int:
        with self._lock:
            return len(self._queue)

    def is_empty(self) -> bool:
        with self._lock:
            return len(self._queue) == 0

    # --- Helpers ---

    def _drop_expired_locked(self) -> None:
        now = time.time()
        while self._queue and (now - self._queue[0].timestamp) > self._expire_seconds:
            self._queue.popleft()
            self._expired_count += 1
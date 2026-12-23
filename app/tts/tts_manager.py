"""Orquestador TTS: recibe eventos, filtra, encola y reproduce.

Persiste configuración en SQLite (a través de Database).
"""

import asyncio
import re
import time

from PySide6.QtCore import QObject, Signal

from app.tts.piper_engine import PiperEngine
from app.tts.tts_queue import TtsQueue, QueueItem


def _clean_text(text: str) -> str:
    """Limpia el texto para que Piper lo lea bien."""
    if not text:
        return ""
    text = re.sub(r'https?://\S+|www\.\S+', '', text)
    text = re.sub(r'@\w+', '', text)
    text = re.sub(r'[^\w\s.,!?¿¡áéíóúñüÁÉÍÓÚÑÜ]', '', text)
    text = text.replace('_', ' ')
    text = text.replace('á', 'a').replace('é', 'e').replace('í', 'i')
    text = text.replace('ó', 'o').replace('ú', 'u').replace('ñ', 'n')
    text = text.replace('Á', 'A').replace('É', 'E').replace('Í', 'I')
    text = text.replace('Ó', 'O').replace('Ú', 'U').replace('Ñ', 'N')
    text = text.replace('ü', 'u').replace('Ü', 'U')
    text = re.sub(r'\s+', ' ', text).strip()
    return text


class TtsManager(QObject):
    """Orquestador del módulo TTS."""

    queue_size_changed = Signal(int)
    speaking_started = Signal(dict)
    speaking_finished = Signal(dict)
    tts_state_changed = Signal(bool)
    stats_changed = Signal(dict)
    output_devices_changed = Signal(list)
    voices_changed = Signal(list)

    def __init__(self, database=None, parent=None):
        super().__init__(parent)
        self.database = database
        self.engine = PiperEngine()
        self.queue = TtsQueue(max_size=10, expire_seconds=15.0, burst_threshold=5, min_interval=0.5)

        self.enabled = True
        self.max_length = 200
        self.ignored_users: set[str] = set()
        self.filtered_words: set[str] = set()
        self.priority_users: set[str] = set()
        self.chat_filter: str = "all"  # "all", "subs", "subs_mods"

        self._last_event: dict | None = None
        self._worker_task: asyncio.Task | None = None
        self._stop_worker = False
        self._running = False

        self._connected_at: float = 0.0
        self._connect_cooldown: float = 3.0
        self._recent_messages: dict[str, float] = {}
        self._dedup_seconds: float = 1.0

        if self.database is not None:
            self._load_from_db()

        self._start_worker()

    def _load_from_db(self):
        try:
            cfg = self.database.get_tts_config()
            if not cfg:
                return

            if cfg.get("voice_model"):
                self.engine.voice_config["model"] = cfg["voice_model"]
            self.engine.voice_config["length_scale"] = cfg.get("length_scale", 1.3)
            self.engine.voice_config["noise_scale"] = cfg.get("noise_scale", 0.3)
            self.engine.voice_config["noise_w"] = cfg.get("noise_w", 0.4)
            self.engine.voice_config["volume"] = cfg.get("volume", 1.0)
            self.engine.voice_config["speaker"] = cfg.get("speaker", 0)

            self.enabled = bool(cfg.get("enabled", 1))
            self.max_length = cfg.get("max_length", 200)

            self.queue.set_max_size(cfg.get("queue_max_size", 10))
            self.queue.set_expire_seconds(cfg.get("expire_seconds", 15.0))
            self.queue.set_min_interval(cfg.get("min_interval", 0.5))
            self.queue.set_burst_threshold(cfg.get("burst_threshold", 5))

            self.engine.set_global_volume(cfg.get("global_volume", 1.0))
            self.engine.set_output_device(cfg.get("output_device"))

            ignored = self.database.get_filters("ignored_users")
            filtered = self.database.get_filters("filtered_words")
            priority = self.database.get_filters("priority_users")
            self.ignored_users = set(u.lower() for u in ignored)
            self.filtered_words = set(w.lower() for w in filtered)
            self.priority_users = set(u.lower() for u in priority)

            self.chat_filter = self.database.get_setting("chat_filter", "all")
        except Exception as e:
            print(f"[TtsManager] error cargando config: {e}")

    def _save_to_db(self, **kwargs):
        if self.database is None:
            return
        try:
            self.database.save_tts_config(**kwargs)
        except Exception as e:
            print(f"[TtsManager] error guardando config: {e}")

    def set_enabled(self, enabled: bool):
        self.enabled = enabled
        if not enabled:
            self.queue.clear()
            self.engine.stop()
        self._save_to_db(enabled=1 if enabled else 0)
        self.tts_state_changed.emit(enabled)

    def set_max_length(self, length: int):
        self.max_length = length
        self._save_to_db(max_length=length)

    def set_ignored_users(self, users: list[str]):
        self.ignored_users = set(u.lower() for u in users)
        if self.database:
            self.database.set_filters("ignored_users", users)

    def set_filtered_words(self, words: list[str]):
        self.filtered_words = set(w.lower() for w in words)
        if self.database:
            self.database.set_filters("filtered_words", words)

    def set_priority_users(self, users: list[str]):
        self.priority_users = set(u.lower() for u in users)
        if self.database:
            self.database.set_filters("priority_users", users)

    def set_chat_filter(self, mode: str):
        """mode: 'all', 'subs', 'subs_mods'"""
        self.chat_filter = mode
        if self.database:
            self.database.set_setting("chat_filter", mode)

    def set_queue_max_size(self, size: int):
        self.queue.set_max_size(size)
        self._save_to_db(queue_max_size=size)

    def set_expire_seconds(self, seconds: float):
        self.queue.set_expire_seconds(seconds)
        self._save_to_db(expire_seconds=seconds)

    def set_min_interval(self, interval: float):
        self.queue.set_min_interval(interval)
        self._save_to_db(min_interval=interval)

    def set_burst_threshold(self, threshold: int):
        self.queue.set_burst_threshold(threshold)
        self._save_to_db(burst_threshold=threshold)

    def set_whitelist_enabled(self, enabled: bool):
        self.queue.set_whitelist_enabled(enabled)

    def set_whitelist_users(self, users: list[str]):
        self.queue.set_whitelist_users(users)

    def get_stats(self) -> dict:
        return self.queue.get_stats()

    def set_global_volume(self, volume: float):
        self.engine.set_global_volume(volume)
        self._save_to_db(global_volume=volume)

    def set_output_device(self, device_index):
        self.engine.set_output_device(device_index)
        self._save_to_db(output_device=device_index)

    def list_output_devices(self) -> list:
        devices = self.engine.list_output_devices()
        self.output_devices_changed.emit(devices)
        return devices

    def set_voice_model(self, model_path: str):
        self.engine.voice_config["model"] = model_path
        self._save_to_db(voice_model=model_path)

    def set_voice_param(self, key: str, value):
        if key in self.engine.voice_config:
            self.engine.voice_config[key] = value
            self._save_to_db(**{key: value})

    def list_voices(self) -> list:
        return self.engine.list_voices()

    def import_voice(self, onnx_path: str, json_path: str | None = None) -> bool:
        import shutil
        import os
        try:
            voices_dir = "assets/voices"
            os.makedirs(voices_dir, exist_ok=True)
            base_name = os.path.splitext(os.path.basename(onnx_path))[0]
            dest_onnx = os.path.join(voices_dir, base_name + ".onnx")
            dest_json = os.path.join(voices_dir, base_name + ".onnx.json")

            shutil.copy2(onnx_path, dest_onnx)
            if json_path and os.path.isfile(json_path):
                shutil.copy2(json_path, dest_json)

            self.voices_changed.emit(self.list_voices())
            return True
        except Exception as e:
            print(f"[TtsManager] error importando voz: {e}")
            return False

    def delete_voice(self, voice_name: str) -> bool:
        import os
        try:
            voices_dir = "assets/voices"
            onnx = os.path.join(voices_dir, voice_name + ".onnx")
            jsonf = os.path.join(voices_dir, voice_name + ".onnx.json")
            if os.path.isfile(onnx):
                os.remove(onnx)
            if os.path.isfile(jsonf):
                os.remove(jsonf)
            self.voices_changed.emit(self.list_voices())
            return True
        except Exception as e:
            print(f"[TtsManager] error eliminando voz: {e}")
            return False

    def on_connection_state(self, state: str):
        if state == "conectado":
            self._connected_at = time.time()
            self._recent_messages.clear()

    def on_event(self, event: dict):
        if not self.enabled:
            return

        if self._connected_at and (time.time() - self._connected_at) < self._connect_cooldown:
            return

        ev_type = event.get("type", "")
        if ev_type != "comment":
            return

        # Filtro por rol
        if self.chat_filter == "subs" and not event.get("is_subscriber", False):
            return
        if self.chat_filter == "subs_mods" and not (event.get("is_subscriber", False) or event.get("is_moderator", False)):
            return

        message = event.get("message", "") or ""
        username = event.get("username", "") or ""

        if not message.strip():
            return

        key = f"{username.lower()}:{message.lower()}"
        now = time.time()
        if key in self._recent_messages and (now - self._recent_messages[key]) < self._dedup_seconds:
            return
        self._recent_messages[key] = now
        if len(self._recent_messages) > 200:
            cutoff = now - self._dedup_seconds * 2
            self._recent_messages = {k: t for k, t in self._recent_messages.items() if t > cutoff}

        clean_msg = _clean_text(message)
        if not clean_msg:
            return

        if len(clean_msg) > self.max_length:
            clean_msg = clean_msg[:self.max_length] + "..."

        if username.lower() in self.ignored_users:
            return

        for word in self.filtered_words:
            if word in clean_msg.lower():
                return

        priority = 10 if username.lower() in self.priority_users else 0

        item = QueueItem(
            text=clean_msg,
            username=username,
            priority=priority,
            event=event,
        )
        self.queue.enqueue(item)
        self.queue_size_changed.emit(self.queue.size())
        self.stats_changed.emit(self.queue.get_stats())

    def pause(self):
        self.queue.pause()

    def resume(self):
        self.queue.resume()

    def clear_queue(self):
        self.queue.clear()
        self.queue_size_changed.emit(0)

    def repeat_last(self):
        if self._last_event is not None:
            msg = _clean_text(self._last_event.get('message', '') or '')
            if msg:
                self.queue.enqueue(QueueItem(
                    text=msg,
                    username=self._last_event.get('username', ''),
                    priority=5,
                    event=self._last_event,
                ))
                self.queue_size_changed.emit(self.queue.size())

    def stop_speaking(self):
        self.engine.stop()

    def _start_worker(self):
        try:
            loop = asyncio.get_event_loop()
            self._worker_task = loop.create_task(self._worker_loop())
        except RuntimeError:
            print("[TtsManager] No hay event loop de asyncio. El worker no arrancó.")

    async def _worker_loop(self):
        self._running = True
        while self._running and not self._stop_worker:
            if self.queue.is_paused() or self.queue.is_empty():
                await asyncio.sleep(0.1)
                continue

            item = self.queue.dequeue()
            if item is None:
                await asyncio.sleep(0.05)
                continue

            self._last_event = item.event
            self.speaking_started.emit(item.event or {})
            self.queue_size_changed.emit(self.queue.size())
            self.stats_changed.emit(self.queue.get_stats())

            try:
                await asyncio.to_thread(self.engine.speak, item.text)
            except Exception as e:
                print(f"[TtsManager] error: {e}")

            self.speaking_finished.emit(item.event or {})
            self.stats_changed.emit(self.queue.get_stats())

            await asyncio.sleep(0.2)

    def shutdown(self):
        self._running = False
        self._stop_worker = True
        if self._worker_task:
            self._worker_task.cancel()
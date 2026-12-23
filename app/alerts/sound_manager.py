"""Gestor de sonidos para alertas.

Usa QMediaPlayer (PySide6) para reproducir WAV, MP3, etc.
Los sonidos se guardan en assets/sounds/.
"""

import os
import shutil
from typing import Optional

from PySide6.QtCore import QObject, Signal, QUrl
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput

from app.utils.paths import get_resource_path


SUPPORTED_EXTENSIONS = (".wav", ".mp3", ".ogg", ".flac")


class SoundManager(QObject):
    """Gestor de la biblioteca de sonidos."""

    sounds_changed = Signal(list)
    playing_changed = Signal(bool)

    def __init__(self, sounds_dir: str = None, parent=None):
        super().__init__(parent)
        if sounds_dir is None:
            sounds_dir = get_resource_path("assets/sounds")
        self.sounds_dir = sounds_dir
        os.makedirs(self.sounds_dir, exist_ok=True)

        self._player = QMediaPlayer()
        self._audio_output = QAudioOutput()
        self._player.setAudioOutput(self._audio_output)
        self._player.playbackStateChanged.connect(self._on_playback_state_changed)

        self._current_sound: Optional[str] = None

    # --- Listar / importar / eliminar ---

    def list_sounds(self) -> list[dict]:
        if not os.path.isdir(self.sounds_dir):
            return []
        sounds = []
        for f in sorted(os.listdir(self.sounds_dir)):
            if f.lower().endswith(SUPPORTED_EXTENSIONS):
                path = os.path.join(self.sounds_dir, f)
                sounds.append({
                    "name": os.path.splitext(f)[0],
                    "file": f,
                    "path": path,
                    "size": os.path.getsize(path),
                })
        return sounds

    def import_sound(self, source_path: str) -> bool:
        try:
            if not os.path.isfile(source_path):
                return False
            ext = os.path.splitext(source_path)[1].lower()
            if ext not in SUPPORTED_EXTENSIONS:
                return False

            dest = os.path.join(self.sounds_dir, os.path.basename(source_path))

            if self._current_sound == os.path.basename(source_path):
                try:
                    self._player.stop()
                    self._player.setSource(QUrl())
                except Exception:
                    pass

            shutil.copy2(source_path, dest)
            self.sounds_changed.emit(self.list_sounds())
            return True
        except Exception as e:
            print(f"[SoundManager] error importando sonido: {e}")
            return False

    def delete_sound(self, file_name: str) -> bool:
        try:
            path = os.path.join(self.sounds_dir, file_name)
            if not os.path.isfile(path):
                return False

            try:
                self._player.stop()
                self._player.setSource(QUrl())
            except Exception:
                pass

            os.remove(path)
            self.sounds_changed.emit(self.list_sounds())
            return True
        except Exception as e:
            print(f"[SoundManager] error eliminando sonido: {e}")
            return False

    # --- Reproducción ---

    def play(self, file_name: str, volume: float = 1.0) -> bool:
        path = os.path.join(self.sounds_dir, file_name)
        if not os.path.isfile(path):
            print(f"[SoundManager] no existe: {path}")
            return False

        try:
            self._current_sound = file_name
            self._audio_output.setVolume(max(0.0, min(1.0, volume)))
            # Reset del player para permitir reproducciones repetidas
            self._player.stop()
            self._player.setSource(QUrl())
            self._player.setSource(QUrl.fromLocalFile(os.path.abspath(path)))
            self._player.play()
            return True
        except Exception as e:
            print(f"[SoundManager] error reproduciendo: {e}")
            return False

    def stop(self):
        try:
            self._player.stop()
        except Exception:
            pass

    def set_volume(self, volume: float):
        self._audio_output.setVolume(max(0.0, min(1.0, volume)))

    def is_playing(self) -> bool:
        return self._player.playbackState() == QMediaPlayer.PlayingState

    def current_sound(self) -> Optional[str]:
        return self._current_sound

    def _on_playback_state_changed(self, state):
        if state == QMediaPlayer.PlayingState:
            self.playing_changed.emit(True)
        else:
            self.playing_changed.emit(False)
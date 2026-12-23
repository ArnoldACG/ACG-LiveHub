"""Motor TTS con Piper. Sin archivos temporales: --output-raw + sounddevice."""

import subprocess
import threading
import time
import os

import sounddevice as sd
import numpy as np

from app.utils.paths import get_resource_path


DEFAULT_VOICE_CONFIG = {
    "model": get_resource_path("assets/voices/es_AR-daniela-high.onnx"),
    "length_scale": 1.3,
    "noise_scale": 0.3,
    "noise_w": 0.4,
    "volume": 1.0,
    "speaker": 0,
}


class PiperEngine:
    """Motor TTS con Piper. Usa --output-raw para streaming sin archivos temporales."""

    def __init__(self, voice_config=None):
        self.voice_config = dict(DEFAULT_VOICE_CONFIG)
        if voice_config:
            self.voice_config.update(voice_config)

        self._sample_rate = 22050
        self._is_playing = False
        self._stop_event = threading.Event()
        self._lock = threading.Lock()
        self._current_stream = None

        self._global_volume = 1.0
        self._output_device = None

    def set_global_volume(self, volume: float):
        self._global_volume = max(0.0, min(2.0, volume))

    def get_global_volume(self) -> float:
        return self._global_volume

    def set_output_device(self, device_index):
        self._output_device = device_index

    def get_output_device(self):
        return self._output_device

    @staticmethod
    def list_output_devices():
        devices = []
        try:
            for i, d in enumerate(sd.query_devices()):
                if d.get("max_output_channels", 0) > 0:
                    devices.append({
                        "index": i,
                        "name": d.get("name", "Desconocido"),
                        "channels": d.get("max_output_channels", 0),
                        "default": i == sd.default.device[1],
                    })
        except Exception as e:
            print(f"[PiperEngine] error listando dispositivos: {e}")
        return devices

    def list_voices(self, voices_dir=None):
        if voices_dir is None:
            voices_dir = get_resource_path("assets/voices")
        if not os.path.isdir(voices_dir):
            return []
        voices = []
        for f in os.listdir(voices_dir):
            if f.endswith(".onnx") and not f.endswith(".onnx.json"):
                name = f[:-5]
                config_path = os.path.join(voices_dir, f + ".json")
                voices.append({
                    "name": name,
                    "model": os.path.join(voices_dir, f),
                    "has_config": os.path.isfile(config_path),
                })
        return voices

    def synthesize_to_pcm(self, text: str, voice_config: dict | None = None) -> bytes | None:
        cfg = dict(self.voice_config)
        if voice_config:
            cfg.update(voice_config)

        # Buscar piper.exe empaquetado; si no, usar el del PATH
        piper_exe = get_resource_path(os.path.join("assets", "piper", "piper.exe"))
        if not os.path.isfile(piper_exe):
            piper_exe = "piper"

        cmd = [
            piper_exe,
            "-m", cfg["model"],
            "--output-raw",
            "--length-scale", str(cfg["length_scale"]),
            "--noise-scale", str(cfg["noise_scale"]),
            "--noise-w-scale", str(cfg["noise_w"]),
            "--volume", str(cfg["volume"]),
        ]
        if cfg.get("speaker", 0):
            cmd.extend(["--speaker", str(cfg["speaker"])])

        try:
            creationflags = 0
            if os.name == "nt":
                creationflags = subprocess.CREATE_NO_WINDOW

            proc = subprocess.run(
                cmd,
                input=text.encode("utf-8"),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=30,
                creationflags=creationflags,
            )
            if proc.returncode != 0:
                print(f"[PiperEngine] error: {proc.stderr.decode('utf-8', errors='ignore')[:200]}")
                return None
            return proc.stdout
        except subprocess.TimeoutExpired:
            print("[PiperEngine] timeout")
            return None
        except Exception as e:
            print(f"[PiperEngine] exception: {e}")
            return None

    def speak(self, text: str, voice_config: dict | None = None) -> bool:
        with self._lock:
            if self._is_playing:
                return False
            self._is_playing = True

        try:
            pcm = self.synthesize_to_pcm(text, voice_config)
            if not pcm:
                return False

            audio = np.frombuffer(pcm, dtype=np.int16).astype(np.float32)
            audio = audio * self._global_volume
            audio = np.clip(audio, -32768, 32767).astype(np.int16)

            self._stop_event.clear()

            try:
                with sd.OutputStream(
                    samplerate=self._sample_rate,
                    channels=1,
                    dtype="int16",
                    device=self._output_device,
                ) as stream:
                    self._current_stream = stream
                    chunk_size = 4096
                    for i in range(0, len(audio), chunk_size):
                        if self._stop_event.is_set():
                            break
                        chunk = audio[i:i + chunk_size]
                        stream.write(chunk)
            except Exception as e:
                print(f"[PiperEngine] error reproduciendo: {e}")
                return False
            finally:
                self._current_stream = None

            return True
        finally:
            with self._lock:
                self._is_playing = False

    def stop(self):
        self._stop_event.set()
        try:
            if self._current_stream is not None:
                self._current_stream.stop()
            sd.stop()
        except Exception:
            pass

    def is_playing(self) -> bool:
        return self._is_playing
"""Dataclasses para modelos de la base de datos."""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class TtsConfig:
    voice_model: str = "assets/voices/es_AR-daniela-high.onnx"
    length_scale: float = 1.3
    noise_scale: float = 0.3
    noise_w: float = 0.4
    volume: float = 1.0
    speaker: int = 0
    enabled: bool = True
    max_length: int = 200
    min_interval: float = 0.5
    queue_max_size: int = 10
    expire_seconds: float = 15.0
    burst_threshold: int = 5
    global_volume: float = 1.0
    output_device: Optional[int] = None


@dataclass
class VoiceProfile:
    name: str
    voice_model: str
    length_scale: float = 1.3
    noise_scale: float = 0.3
    noise_w: float = 0.4
    volume: float = 1.0
    speaker: int = 0
    event_type: Optional[str] = None   # "gift", "follow", etc.
    username: Optional[str] = None     # si es un perfil por usuario
"""Orquestador multi-plataforma para proveedores de streaming.

Permite conectar simultáneamente a TikTok, Twitch y Kick y reenvía todos
los eventos normalizados (con campo 'platform') a través de señales unificadas.
"""

import logging
from typing import Optional

from PySide6.QtCore import QObject, Signal

from app.providers.base_provider import BaseProvider

logger = logging.getLogger(__name__)


class ProviderManager(QObject):
    """Gestiona múltiples proveedores (TikTok, Twitch, Kick) en paralelo."""

    event_received = Signal(dict)
    platform_state_changed = Signal(str, str)  # (platform, state)
    any_connected_changed = Signal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.providers: dict[str, BaseProvider] = {}
        self._states: dict[str, str] = {}
        self._usernames: dict[str, str] = {}
        self._was_any_connected: bool = False

    def register_provider(self, platform: str, provider: BaseProvider) -> None:
        """Registra un proveedor bajo el nombre de plataforma."""
        platform = platform.lower()
        provider.platform = platform
        self.providers[platform] = provider
        self._states[platform] = "desconectado"
        self._usernames[platform] = ""

        provider.connection_state_changed.connect(
            lambda state, p=platform: self._on_provider_state(p, state)
        )
        provider.event_received.connect(
            lambda event, p=platform: self._on_provider_event(p, event)
        )
        logger.info("Proveedor registrado: %s", platform)

    def get_provider(self, platform: str) -> Optional[BaseProvider]:
        return self.providers.get(platform.lower())

    def get_state(self, platform: str) -> str:
        return self._states.get(platform.lower(), "desconectado")

    def get_username(self, platform: str) -> str:
        return self._usernames.get(platform.lower(), "")

    def get_all_states(self) -> dict[str, str]:
        return dict(self._states)

    def get_connected_platforms(self) -> list[str]:
        return [p for p, s in self._states.items() if s == "conectado"]

    def any_connected(self) -> bool:
        return any(s == "conectado" for s in self._states.values())

    async def connect_platform(self, platform: str, username: str) -> bool:
        """Inicia la conexión en una plataforma específica."""
        platform = platform.lower()
        provider = self.providers.get(platform)
        if provider is None:
            logger.warning("Proveedor no registrado: %s", platform)
            self.platform_state_changed.emit(platform, "error")
            return False
        self._usernames[platform] = (username or "").strip().lstrip("@")
        return await provider.start(username)

    async def disconnect_platform(self, platform: str) -> None:
        """Detiene la conexión en una plataforma específica."""
        platform = platform.lower()
        provider = self.providers.get(platform)
        if provider is None:
            return
        await provider.stop()
        self._usernames[platform] = ""

    async def disconnect_all(self) -> None:
        """Desconecta todas las plataformas registradas."""
        for platform, provider in list(self.providers.items()):
            try:
                await provider.stop()
            except Exception as e:
                logger.error("Error desconectando %s: %s", platform, e)
            self._usernames[platform] = ""

    def _on_provider_state(self, platform: str, state: str) -> None:
        self._states[platform] = state
        if state in ("desconectado", "stream_offline", "transmision_finalizada", "error", "device_blocked"):
            self._usernames[platform] = ""

        self.platform_state_changed.emit(platform, state)

        now_any = self.any_connected()
        if now_any != self._was_any_connected:
            self._was_any_connected = now_any
            self.any_connected_changed.emit(now_any)

    def _on_provider_event(self, platform: str, event: dict) -> None:
        if not event.get("platform"):
            event = dict(event)
            event["platform"] = platform
        self.event_received.emit(event)

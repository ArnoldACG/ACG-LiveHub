"""Proveedor de Kick usando kicksdk-py (Centrifugo).

Kick cambió su sistema de chat de Pusher a Centrifugo en octubre de 2026.
kicksdk-py maneja el protocolo, los tokens y la reconexión automática.
"""

import asyncio
import logging
from datetime import datetime, timezone

import kicksdk.aio

from app.providers.base_provider import BaseProvider

logger = logging.getLogger(__name__)


def _normalize_kick_event(event: dict) -> dict | None:
    """Normaliza un evento de kicksdk al formato estándar de ACG LiveHub."""
    ev_type = event.get("type", "")
    ts = datetime.now(timezone.utc)

    if ev_type == "chat_message":
        sender = event.get("sender") or {}
        username = sender.get("username") or ""
        badges = sender.get("badges") or []
        badges_v2 = sender.get("badges_v2") or []
        badge_names = [b.get("kind", "") for b in badges] + [b.get("name", "") for b in badges_v2]
        is_mod = "moderator" in badge_names
        is_sub = "subscriber" in badge_names or "sub" in badge_names
        return {
            "platform": "kick",
            "type": "comment",
            "username": username,
            "message": event.get("content") or "",
            "timestamp": ts,
            "gift_name": None,
            "gift_count": None,
            "likes_count": None,
            "is_subscriber": is_sub,
            "is_moderator": is_mod,
            "metadata": {"id": event.get("id")},
        }

    if ev_type == "subscription":
        return {
            "platform": "kick",
            "type": "subscription",
            "username": event.get("username") or "",
            "message": "",
            "timestamp": ts,
            "gift_name": "Sub",
            "gift_count": event.get("months") or 1,
            "likes_count": None,
            "is_subscriber": True,
            "is_moderator": False,
            "metadata": {"months": event.get("months") or 1},
        }

    if ev_type == "gifted_subscriptions":
        gifts = event.get("gifted_usernames") or []
        count = len(gifts) if gifts else 1
        return {
            "platform": "kick",
            "type": "gift",
            "username": event.get("gifter_username") or "",
            "message": "",
            "timestamp": ts,
            "gift_name": "Gifted Subs",
            "gift_count": count,
            "likes_count": None,
            "is_subscriber": False,
            "is_moderator": False,
            "metadata": {"gifted_usernames": gifts},
        }

    if ev_type == "followers_updated":
        return {
            "platform": "kick",
            "type": "follower",
            "username": event.get("username") or "",
            "message": "",
            "timestamp": ts,
            "gift_name": None,
            "gift_count": None,
            "likes_count": None,
            "is_subscriber": False,
            "is_moderator": False,
            "metadata": {},
        }

    return None


class KickProvider(BaseProvider):
    """Proveedor Kick usando kicksdk-py (Centrifugo)."""

    platform = "kick"

    def __init__(self):
        super().__init__()
        self._task: asyncio.Task | None = None
        self._chat = None
        self._should_reconnect: bool = False

    async def start(self, username: str = "") -> bool:
        self.reset_state()
        raw = (username or "").strip().lstrip("@")
        if not raw:
            self.connection_state_changed.emit("error")
            return False

        chatroom_id = raw
        channel_id = None
        if ":" in raw:
            parts = raw.split(":", 1)
            chatroom_id = parts[0]
            channel_id = parts[1]

        if not chatroom_id.isdigit():
            logger.warning("Kick: se necesita el chatroom_id numérico (ej. 103099780)")
            self.connection_state_changed.emit("error")
            return False

        self._username = chatroom_id
        self._should_reconnect = True
        self.connection_state_changed.emit("conectando")
        self._task = asyncio.create_task(self._run_loop(chatroom_id, channel_id))
        return True

    async def stop(self) -> None:
        self._should_reconnect = False
        if self._chat is not None:
            try:
                await self._chat.close()
            except Exception:
                pass
            self._chat = None
        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except (asyncio.CancelledError, Exception):
                pass
        self._task = None
        self._connected = False
        self.connection_state_changed.emit("desconectado")

    async def _run_loop(self, chatroom_id: str, channel_id: str | None) -> None:
        """Conecta con kicksdk.aio.connect_chat y reenvía eventos."""
        try:
            chatroom_int = int(chatroom_id)
            channel_int = int(channel_id) if channel_id else None

            async with kicksdk.aio.connect_chat(chatroom_int, channel_int) as chat:
                self._chat = chat
                self._connected = True
                self.connection_state_changed.emit("conectado")
                logger.info("Conectado a Kick (chatroom %s)", chatroom_id)

                async for e in chat:
                    ev = _normalize_kick_event(e.get("event", {}))
                    if ev:
                        self.event_received.emit(ev)

        except asyncio.CancelledError:
            self._connected = False
            self.connection_state_changed.emit("desconectado")
            raise
        except Exception as e:
            logger.error("Error en KickProvider: %s", e)
            self._connected = False
            self.connection_state_changed.emit("error")
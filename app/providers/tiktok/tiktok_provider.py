"""TikTokLive provider usando qasync (asyncio integrado con Qt).

Sin QThread, sin moveToThread, sin call_soon_threadsafe.
Todo corre en el loop de Qt+asyncio.
"""

import asyncio
import logging
from datetime import datetime, timezone

from TikTokLive import TikTokLiveClient
from TikTokLive.events import (
    ConnectEvent,
    DisconnectEvent,
    LiveEndEvent,
    CommentEvent,
    GiftEvent,
    LikeEvent,
    FollowEvent,
    ShareEvent,
)
from TikTokLive.client.errors import UserOfflineError, WebcastBlockedError
from app.providers.base_provider import BaseProvider

logger = logging.getLogger(__name__)


def _get_username(event) -> str:
    user = getattr(event, "user", None)
    if not user:
        return ""
    return getattr(user, "nickname", None) or getattr(user, "unique_id", "") or ""


def _get_timestamp(event) -> datetime:
    ts = getattr(event, "timestamp", None)
    if ts:
        try:
            return datetime.fromtimestamp(ts, tz=timezone.utc)
        except (ValueError, OSError, TypeError):
            pass
    return datetime.now(timezone.utc)


def _is_tiktok_subscriber(event) -> bool:
    """TikTokLive expone 'user_is_super_fan' en CommentEvent (aprox. sub)."""
    return bool(getattr(event, "user_is_super_fan", False))


def _is_tiktok_moderator(event) -> bool:
    """TikTokLive no expone un flag directo de moderador en todos los eventos."""
    user = getattr(event, "user", None)
    if not user:
        return False
    return bool(getattr(user, "is_moderator", False))


def _normalize_comment(event) -> dict:
    content = getattr(event, "content", None) or getattr(event, "comment", None) or ""
    return {
        "platform": "tiktok",
        "type": "comment",
        "username": _get_username(event),
        "message": content,
        "timestamp": _get_timestamp(event),
        "gift_name": None,
        "gift_count": None,
        "likes_count": None,
        "is_subscriber": _is_tiktok_subscriber(event),
        "is_moderator": _is_tiktok_moderator(event),
        "metadata": {},
    }


def _normalize_gift(event, gift_info: dict | None = None) -> dict:
    gift_id = getattr(event, "gift_id", None)
    gift_name = ""
    if gift_info and gift_id in gift_info:
        info = gift_info[gift_id]
        gift_name = getattr(info, "name", None) or (info.get("name") if isinstance(info, dict) else "") or ""
    return {
        "platform": "tiktok",
        "type": "gift",
        "username": _get_username(event),
        "message": None,
        "timestamp": _get_timestamp(event),
        "gift_name": gift_name,
        "gift_count": getattr(event, "repeat_count", 1) or 1,
        "likes_count": None,
        "is_subscriber": _is_tiktok_subscriber(event),
        "is_moderator": _is_tiktok_moderator(event),
        "metadata": {},
    }


def _normalize_like(event) -> dict:
    return {
        "platform": "tiktok",
        "type": "like",
        "username": _get_username(event),
        "message": None,
        "timestamp": _get_timestamp(event),
        "gift_name": None,
        "gift_count": None,
        "likes_count": getattr(event, "count", 1) or 1,
        "is_subscriber": _is_tiktok_subscriber(event),
        "is_moderator": _is_tiktok_moderator(event),
        "metadata": {},
    }


def _normalize_follow(event) -> dict:
    return {
        "platform": "tiktok",
        "type": "follower",
        "username": _get_username(event),
        "message": None,
        "timestamp": _get_timestamp(event),
        "gift_name": None,
        "gift_count": None,
        "likes_count": None,
        "is_subscriber": _is_tiktok_subscriber(event),
        "is_moderator": _is_tiktok_moderator(event),
        "metadata": {},
    }


def _normalize_share(event) -> dict:
    return {
        "platform": "tiktok",
        "type": "share",
        "username": _get_username(event),
        "message": None,
        "timestamp": _get_timestamp(event),
        "gift_name": None,
        "gift_count": None,
        "likes_count": None,
        "is_subscriber": _is_tiktok_subscriber(event),
        "is_moderator": _is_tiktok_moderator(event),
        "metadata": {},
    }


class TikTokProvider(BaseProvider):
    """Proveedor TikTok LIVE. Usa asyncio (qasync) directamente."""

    platform = "tiktok"

    def __init__(self):
        super().__init__()
        self.client: TikTokLiveClient | None = None
        self._task: asyncio.Task | None = None
        self._should_reconnect: bool = False
        self._reconnect_attempts: int = 0
        self._max_reconnect_attempts: int = 5
        self._reconnect_base_delay: float = 5.0

    @property
    def is_connected(self) -> bool:
        if self.client is not None:
            try:
                return bool(self.client.connected)
            except Exception:
                return False
        return False

    async def start(self, username: str = "") -> bool:
        self.reset_state()

        username = (username or "").strip()
        if not username:
            return False
        if not username.startswith("@"):
            username = "@" + username
        self._username = username
        self._should_reconnect = True
        self._reconnect_attempts = 0

        logger.info("Conectando a %s", self._username)
        self.connection_state_changed.emit("conectando")

        try:
            self.client = TikTokLiveClient(unique_id=self._username)

            self.client.add_listener(ConnectEvent, self._on_connect)
            self.client.add_listener(DisconnectEvent, self._on_disconnect)
            self.client.add_listener(LiveEndEvent, self._on_live_end)
            self.client.add_listener(CommentEvent, self._on_comment)
            self.client.add_listener(GiftEvent, self._on_gift)
            self.client.add_listener(LikeEvent, self._on_like)
            self.client.add_listener(FollowEvent, self._on_follow)
            self.client.add_listener(ShareEvent, self._on_share)

            self._task = asyncio.create_task(self._run_start())
            return True

        except WebcastBlockedError:
            self._connected = False
            self.connection_state_changed.emit("device_blocked")
            logger.warning("TikTokLive bloqueó la conexión (DEVICE_BLOCKED) para %s", self._username)
            return False

        except Exception as e:
            self._connected = False
            self.connection_state_changed.emit("error")
            logger.error("Error en start: %s", e)
            return False

    async def stop(self) -> None:
        self._should_reconnect = False
        self._reconnect_attempts = 0
        logger.info("Desconectando de %s", self._username)
        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            except Exception:
                pass

        if self.client is not None:
            try:
                await self.client.disconnect()
            except Exception as e:
                logger.debug("client.disconnect() error (ignorado): %s", e)

        self._task = None
        self.client = None
        self._connected = False
        self.connection_state_changed.emit("desconectado")

    async def _run_start(self) -> None:
        if self.client is None:
            return
        while self._should_reconnect:
            try:
                await self.client.start(fetch_gift_info=True)
                self._reconnect_attempts = 0
                try:
                    await asyncio.Event().wait()
                except asyncio.CancelledError:
                    logger.info("TikTok task cancelled")
                    raise

            except UserOfflineError:
                self._should_reconnect = False
                self._connected = False
                self.connection_state_changed.emit("stream_offline")
                logger.info("Stream offline: %s", self._username)
                return

            except WebcastBlockedError as e:
                self._should_reconnect = False
                self._connected = False
                self.connection_state_changed.emit("device_blocked")
                logger.warning("TikTokLive bloqueó la conexión (DEVICE_BLOCKED): %s", e)
                return

            except asyncio.CancelledError:
                self._connected = False
                self.connection_state_changed.emit("desconectado")
                raise

            except Exception as e:
                self._connected = False
                logger.error("Error en _run_start: %s", e, exc_info=True)
                if not self._should_reconnect or self._reconnect_attempts >= self._max_reconnect_attempts:
                    self.connection_state_changed.emit("error")
                    return

                self._reconnect_attempts += 1
                delay = self._reconnect_base_delay * (2 ** (self._reconnect_attempts - 1))
                logger.info(
                    "Reintentando conexión a %s en %.0fs (intento %d/%d)",
                    self._username,
                    delay,
                    self._reconnect_attempts,
                    self._max_reconnect_attempts,
                )
                self.connection_state_changed.emit("conectando")
                try:
                    await asyncio.sleep(delay)
                except asyncio.CancelledError:
                    self._connected = False
                    self.connection_state_changed.emit("desconectado")
                    raise

    # --- Handlers ---

    def _on_connect(self, event: ConnectEvent) -> None:
        self._connected = True
        logger.info("Conectado a %s", self._username)
        self.connection_state_changed.emit("conectado")

    def _on_disconnect(self, event: DisconnectEvent) -> None:
        self._connected = False
        logger.info("DisconnectEvent recibido para %s", self._username)
        self.connection_state_changed.emit("desconectado")

    def _on_live_end(self, event: LiveEndEvent) -> None:
        self._should_reconnect = False
        self._connected = False
        logger.info("LiveEndEvent recibido para %s", self._username)
        self.connection_state_changed.emit("transmision_finalizada")

    def _on_comment(self, event: CommentEvent) -> None:
        self.event_received.emit(_normalize_comment(event))

    def _on_gift(self, event: GiftEvent) -> None:
        gift_info = None
        try:
            gift_info = self.client.gift_info if self.client else None
        except Exception:
            gift_info = None
        self.event_received.emit(_normalize_gift(event, gift_info))

    def _on_like(self, event: LikeEvent) -> None:
        self.event_received.emit(_normalize_like(event))

    def _on_follow(self, event: FollowEvent) -> None:
        self.event_received.emit(_normalize_follow(event))

    def _on_share(self, event: ShareEvent) -> None:
        self.event_received.emit(_normalize_share(event))
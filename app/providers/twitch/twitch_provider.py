"""Proveedor de Twitch usando IRC sobre WebSocket (aiohttp).

Conexión anónima (justinfan) sin requerir OAuth para leer chat público,
suscripciones, raids y bits (cheer) en tiempo real.
"""

import asyncio
import logging
import random
import re
from datetime import datetime, timezone

import aiohttp

from app.providers.base_provider import BaseProvider

logger = logging.getLogger(__name__)

TWITCH_WS_URL = "wss://irc-ws.chat.twitch.tv:443"


def _unescape_tag(value: str) -> str:
    return (
        value.replace("\\s", " ")
        .replace("\\:", ";")
        .replace("\\\\", "\\")
        .replace("\\r", "\r")
        .replace("\\n", "\n")
    )


def parse_irc_line(line: str) -> dict | None:
    """Parsea una línea IRCv3 de Twitch y la normaliza al dict estándar de ACG LiveHub."""
    line = line.strip()
    if not line:
        return None

    tags: dict[str, str] = {}
    rest = line

    if rest.startswith("@"):
        parts = rest.split(" ", 1)
        if len(parts) < 2:
            return None
        for item in parts[0][1:].split(";"):
            if "=" in item:
                k, v = item.split("=", 1)
                tags[k] = _unescape_tag(v)
        rest = parts[1]

    prefix = ""
    if rest.startswith(":"):
        parts = rest.split(" ", 1)
        if len(parts) < 2:
            return None
        prefix = parts[0][1:]
        rest = parts[1]

    trailing = ""
    if " :" in rest:
        rest, trailing = rest.split(" :", 1)

    tokens = rest.split()
    if not tokens:
        return None
    command = tokens[0]

    ts = datetime.now(timezone.utc)
    if "tmi-sent-ts" in tags:
        try:
            ts = datetime.fromtimestamp(int(tags["tmi-sent-ts"]) / 1000.0, tz=timezone.utc)
        except (ValueError, OSError):
            pass

    if command == "PRIVMSG":
        username = tags.get("display-name") or prefix.split("!", 1)[0] or ""
        bits = int(tags["bits"]) if tags.get("bits", "").isdigit() else 0
        badges = tags.get("badges", "")
        badge_names = [b.split("/")[0] for b in badges.split(",") if "/" in b]
        is_mod = "moderator" in badge_names
        is_sub = "subscriber" in badge_names or int(tags.get("subscriber", "0") or 0) > 0

        if bits > 0:
            return {
                "platform": "twitch",
                "type": "cheer",
                "username": username,
                "message": trailing,
                "timestamp": ts,
                "gift_name": "Bits",
                "gift_count": bits,
                "likes_count": None,
                "is_subscriber": is_sub,
                "is_moderator": is_mod,
                "metadata": {"bits": bits},
            }
        return {
            "platform": "twitch",
            "type": "comment",
            "username": username,
            "message": trailing,
            "timestamp": ts,
            "gift_name": None,
            "gift_count": None,
            "likes_count": None,
            "is_subscriber": is_sub,
            "is_moderator": is_mod,
            "metadata": {"badges": badges},
        }

    if command == "USERNOTICE":
        msg_id = tags.get("msg-id", "")
        username = tags.get("display-name") or tags.get("login") or ""
        if msg_id in ("sub", "resub", "subgift", "anonsubgift"):
            months = int(tags["msg-param-cumulative-months"]) if tags.get("msg-param-cumulative-months", "").isdigit() else 1
            return {
                "platform": "twitch",
                "type": "subscription",
                "username": username,
                "message": trailing or tags.get("system-msg", ""),
                "timestamp": ts,
                "gift_name": msg_id,
                "gift_count": months,
                "likes_count": None,
                "is_subscriber": True,
                "is_moderator": False,
                "metadata": {"msg_id": msg_id, "months": months},
            }
        if msg_id == "raid":
            viewers = int(tags["msg-param-viewerCount"]) if tags.get("msg-param-viewerCount", "").isdigit() else 0
            return {
                "platform": "twitch",
                "type": "raid",
                "username": tags.get("msg-param-displayName") or username,
                "message": tags.get("system-msg", ""),
                "timestamp": ts,
                "gift_name": "Raid",
                "gift_count": viewers,
                "likes_count": None,
                "is_subscriber": False,
                "is_moderator": False,
                "metadata": {"viewers": viewers},
            }

    return None


class TwitchProvider(BaseProvider):
    """Proveedor Twitch por WebSocket IRC anónimo (aiohttp)."""

    platform = "twitch"

    def __init__(self):
        super().__init__()
        self._task: asyncio.Task | None = None
        self._session: aiohttp.ClientSession | None = None
        self._ws: aiohttp.ClientWebSocketResponse | None = None
        self._should_reconnect: bool = False
        self._reconnect_attempts: int = 0
        self._max_reconnect_attempts: int = 5
        self._reconnect_base_delay: float = 5.0

    async def start(self, username: str = "") -> bool:
        self.reset_state()
        channel = (username or "").strip().lstrip("#@").lower()
        if not channel or not re.match(r"^[a-z0-9_]+$", channel):
            self.connection_state_changed.emit("error")
            return False

        self._username = channel
        self._should_reconnect = True
        self._reconnect_attempts = 0
        self.connection_state_changed.emit("conectando")
        self._task = asyncio.create_task(self._run_loop())
        return True

    async def stop(self) -> None:
        self._should_reconnect = False
        self._reconnect_attempts = 0
        if self._ws and not self._ws.closed:
            try:
                await self._ws.close()
            except Exception:
                pass
        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except (asyncio.CancelledError, Exception):
                pass
        if self._session and not self._session.closed:
            try:
                await self._session.close()
            except Exception:
                pass
        self._ws = None
        self._session = None
        self._task = None
        self._connected = False
        self.connection_state_changed.emit("desconectado")

    async def _run_loop(self) -> None:
        while self._should_reconnect:
            try:
                self._session = aiohttp.ClientSession()
                async with self._session.ws_connect(TWITCH_WS_URL, heartbeat=30.0) as ws:
                    self._ws = ws
                    nick = f"justinfan{random.randint(10000, 99999)}"
                    await ws.send_str("CAP REQ :twitch.tv/tags twitch.tv/commands\r\n")
                    await ws.send_str(f"NICK {nick}\r\n")
                    await ws.send_str(f"JOIN #{self._username}\r\n")

                    self._connected = True
                    self._reconnect_attempts = 0
                    self.connection_state_changed.emit("conectado")
                    logger.info("Conectado a Twitch #%s", self._username)

                    async for msg in ws:
                        if msg.type == aiohttp.WSMsgType.TEXT:
                            for raw_line in msg.data.split("\r\n"):
                                if raw_line.startswith("PING "):
                                    await ws.send_str("PONG " + raw_line[5:] + "\r\n")
                                    continue
                                ev = parse_irc_line(raw_line)
                                if ev:
                                    self.event_received.emit(ev)
                        elif msg.type in (aiohttp.WSMsgType.CLOSED, aiohttp.WSMsgType.ERROR):
                            break
            except asyncio.CancelledError:
                self._connected = False
                self.connection_state_changed.emit("desconectado")
                raise
            except Exception as e:
                logger.error("Error en TwitchProvider: %s", e)
            finally:
                self._ws = None
                if self._session and not self._session.closed:
                    await self._session.close()
                self._session = None
                self._connected = False

            if not self._should_reconnect:
                return
            if self._reconnect_attempts >= self._max_reconnect_attempts:
                self.connection_state_changed.emit("error")
                return

            self._reconnect_attempts += 1
            delay = self._reconnect_base_delay * (2 ** (self._reconnect_attempts - 1))
            logger.info("Reintentando Twitch #%s en %.0fs (%d/%d)", self._username, delay, self._reconnect_attempts, self._max_reconnect_attempts)
            self.connection_state_changed.emit("conectando")
            try:
                await asyncio.sleep(delay)
            except asyncio.CancelledError:
                self.connection_state_changed.emit("desconectado")
                raise
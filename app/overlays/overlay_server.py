"""Servidor local HTTP + WebSocket para overlays.

Sirve las plantillas HTML (notifications, like, chat) y envía eventos
en tiempo real vía WebSocket. Puerto por defecto: 8080.
"""

import asyncio
import json
import logging
import os
from typing import Optional

from aiohttp import web, WSMsgType

from PySide6.QtCore import QObject, Signal

from app.utils.paths import get_resource_path

logger = logging.getLogger(__name__)


class OverlayServer(QObject):
    """Servidor HTTP + WebSocket para overlays."""

    server_started = Signal(str)
    server_stopped = Signal()
    server_error = Signal(str)

    def __init__(self, host: str = "127.0.0.1", port: int = 8080, parent=None):
        super().__init__(parent)
        self.host = host
        self.port = port
        self._app: Optional[web.Application] = None
        self._runner: Optional[web.AppRunner] = None
        self._site: Optional[web.TCPSite] = None
        self._websockets: set[web.WebSocketResponse] = set()
        self._running = False

    @property
    def base_url(self) -> str:
        return f"http://{self.host}:{self.port}"

    async def start(self):
        if self._running:
            return
        try:
            self._app = web.Application()
            self._app.router.add_get("/", self._handle_index)
            self._app.router.add_get("/overlay/notifications", self._handle_notifications)
            self._app.router.add_get("/overlay/like", self._handle_like)
            self._app.router.add_get("/overlay/chat", self._handle_chat)
            self._app.router.add_get("/overlay/timer", self._handle_timer)
            self._app.router.add_get("/ws", self._handle_ws)
            self._app.router.add_get("/health", self._handle_health)

            self._runner = web.AppRunner(self._app)
            await self._runner.setup()
            self._site = web.TCPSite(self._runner, self.host, self.port)
            await self._site.start()

            self._running = True
            logger.info("OverlayServer iniciado en %s", self.base_url)
            self.server_started.emit(self.base_url)
            print(f"[OverlayServer] iniciado en {self.base_url}")
        except Exception as e:
            self.server_error.emit(str(e))
            logger.error("Error iniciando OverlayServer: %s", e)
            print(f"[OverlayServer] error al iniciar: {e}")
            raise

    async def stop(self):
        if not self._running:
            return
        try:
            for ws in list(self._websockets):
                await ws.close()
            self._websockets.clear()
            if self._site:
                await self._site.stop()
            if self._runner:
                await self._runner.cleanup()
            self._running = False
            logger.info("OverlayServer detenido")
            self.server_stopped.emit()
            print("[OverlayServer] detenido")
        except Exception as e:
            logger.error("Error deteniendo OverlayServer: %s", e)
            print(f"[OverlayServer] error al detener: {e}")

    async def _serve_template(self, name: str):
        template_path = get_resource_path(os.path.join("app", "overlays", "templates", f"{name}.html"))
        if os.path.isfile(template_path):
            with open(template_path, "r", encoding="utf-8") as f:
                html = f.read()
            return web.Response(text=html, content_type="text/html")
        return web.Response(text=f"Overlay '{name}' no encontrado", status=404)

    async def _handle_notifications(self, request):
        return await self._serve_template("notifications")

    async def _handle_like(self, request):
        return await self._serve_template("like")

    async def _handle_chat(self, request):
        return await self._serve_template("chat")

    async def _handle_timer(self, request):
        return await self._serve_template("timer")

    async def _handle_index(self, request):
        html = (
            "<html><body style='background:#1e1e1e;color:#e0e0e0;font-family:sans-serif;padding:40px'>"
            "<h1>ACG LIVEHUB - Overlays</h1>"
            "<p>Endpoints disponibles:</p>"
            "<ul>"
            "<li><a href='/overlay/notifications?show=follower,gift,share' style='color:#81c784'>/overlay/notifications</a> (follower, gift, share)</li>"
            "<li><a href='/overlay/like' style='color:#81c784'>/overlay/like</a> (likes)</li>"
            "<li><a href='/overlay/chat' style='color:#81c784'>/overlay/chat</a> (chat)</li>"
            "<li><a href='/overlay/timer' style='color:#81c784'>/overlay/timer</a> (cronómetro extensible)</li>"
            "<li><a href='/ws' style='color:#81c784'>/ws</a> (WebSocket)</li>"
            "<li><a href='/health' style='color:#81c784'>/health</a></li>"
            "</ul>"
            "</body></html>"
        )
        return web.Response(text=html, content_type="text/html")

    async def _handle_health(self, request):
        return web.json_response({
            "status": "ok",
            "clients": len(self._websockets),
            "url": self.base_url,
        })

    async def _handle_ws(self, request):
        ws = web.WebSocketResponse()
        await ws.prepare(request)
        self._websockets.add(ws)
        logger.info("Cliente WS conectado (%d total)", len(self._websockets))
        print(f"[OverlayServer] cliente WS conectado ({len(self._websockets)} total)")
        try:
            async for msg in ws:
                if msg.type == WSMsgType.ERROR:
                    logger.warning("ws error: %s", ws.exception())
                    print(f"[OverlayServer] ws error: {ws.exception()}")
        finally:
            self._websockets.discard(ws)
            logger.info("Cliente WS desconectado (%d total)", len(self._websockets))
            print(f"[OverlayServer] cliente WS desconectado ({len(self._websockets)} total)")
        return ws

    async def broadcast(self, event: dict):
        if not self._websockets:
            return
        message = json.dumps(event, default=str)
        dead = set()
        for ws in list(self._websockets):
            try:
                await ws.send_str(message)
            except Exception:
                dead.add(ws)
        for ws in dead:
            self._websockets.discard(ws)
"""Página de Conexión multi-plataforma (TikTok, Twitch, Kick).

Cada plataforma tiene su propio campo de usuario, botones Conectar/Desconectar
y estado visual independiente, usando ProviderManager.
"""

import asyncio

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QFrame, QGroupBox
)
from PySide6.QtCore import Qt, Signal

from app.providers.provider_manager import ProviderManager
from app.providers.tiktok.tiktok_provider import TikTokProvider
from app.providers.twitch.twitch_provider import TwitchProvider
from app.providers.kick.kick_provider import KickProvider

PLATFORM_META = [
    ("tiktok", "TikTok LIVE", "#ff2c55", "Usuario sin @ (ej: midonadofan)"),
    ("twitch", "Twitch", "#9146ff", "Nombre del canal (ej: ibai)"),
    ("kick", "Kick", "#53fc18", "Canal o chatroom_id numérico"),
]

STATE_LABELS = {
    "conectando": ("Conectando...", "#ff9800"),
    "conectado": ("Conectado", "#4caf50"),
    "desconectado": ("Desconectado", "#bfbfbf"),
    "stream_offline": ("Stream offline", "#f44336"),
    "transmision_finalizada": ("Transmisión finalizada", "#ff9800"),
    "error": ("Error", "#f44336"),
    "device_blocked": ("Bloqueado (reintenta luego o usa ID)", "#f44336"),
}


class ConnectionPage(QWidget):
    """Página de conexión con barras independientes para TikTok, Twitch y Kick."""

    connection_state_changed = Signal(str)
    connection_username_changed = Signal(str)
    event_received = Signal(dict)

    def __init__(self, tts_manager=None, provider_manager: ProviderManager | None = None, parent=None):
        super().__init__(parent)
        self.tts_manager = tts_manager
        if provider_manager is None:
            provider_manager = ProviderManager()
            provider_manager.register_provider("tiktok", TikTokProvider())
            provider_manager.register_provider("twitch", TwitchProvider())
            provider_manager.register_provider("kick", KickProvider())
        self.provider_manager = provider_manager
        self._widgets: dict[str, dict] = {}
        self._usernames: dict[str, str] = {}

        self.provider_manager.platform_state_changed.connect(self._on_platform_state)
        self.provider_manager.event_received.connect(self._on_event)

        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 24, 32, 24)
        layout.setSpacing(12)

        title = QLabel("Conexiones")
        title.setStyleSheet("color: #e0e0e0; font-size: 22px; font-weight: bold;")
        layout.addWidget(title)

        desc = QLabel("Conecta una o varias plataformas al mismo tiempo. Cada una usa su propio usuario.")
        desc.setStyleSheet("color: #bfbfbf; font-size: 13px;")
        layout.addWidget(desc)

        for key, label, color, placeholder in PLATFORM_META:
            box = QGroupBox(label)
            box.setStyleSheet(
                f"QGroupBox {{ font-weight: bold; color: {color}; border: 1px solid #3e3e42; "
                f"border-radius: 6px; margin-top: 8px; padding: 10px 12px 8px 12px; }}"
                f"QGroupBox::title {{ subcontrol-origin: margin; left: 10px; padding: 0 4px; }}"
            )
            vbox = QVBoxLayout(box)
            vbox.setSpacing(6)

            row = QHBoxLayout()
            inp = QLineEdit()
            inp.setPlaceholderText(placeholder)
            inp.setFixedHeight(34)
            inp.returnPressed.connect(lambda p=key: self._on_connect_clicked(p))
            row.addWidget(inp, 1)

            btn_connect = QPushButton("Conectar")
            btn_connect.setFixedHeight(34)
            btn_connect.setFixedWidth(110)
            btn_connect.clicked.connect(lambda _=False, p=key: self._on_connect_clicked(p))
            row.addWidget(btn_connect)

            btn_disconnect = QPushButton("Desconectar")
            btn_disconnect.setFixedHeight(34)
            btn_disconnect.setFixedWidth(110)
            btn_disconnect.setEnabled(False)
            btn_disconnect.clicked.connect(lambda _=False, p=key: self._on_disconnect_clicked(p))
            row.addWidget(btn_disconnect)

            vbox.addLayout(row)

            state_lbl = QLabel("Estado: Desconectado")
            state_lbl.setStyleSheet("color: #bfbfbf; font-size: 12px;")
            vbox.addWidget(state_lbl)

            self._widgets[key] = {
                "input": inp,
                "connect": btn_connect,
                "disconnect": btn_disconnect,
                "state": state_lbl,
            }
            layout.addWidget(box)

        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setStyleSheet("color: #3e3e42;")
        layout.addWidget(line)

        log_title = QLabel("Eventos recibidos (últimos 20):")
        log_title.setStyleSheet("color: #bfbfbf; font-size: 12px;")
        layout.addWidget(log_title)

        self.event_log = QLabel("Esperando eventos...")
        self.event_log.setStyleSheet(
            "color: #81c784; font-size: 12px; padding: 8px; "
            "background-color: #1e1e1e; border: 1px solid #3e3e42; border-radius: 4px;"
        )
        self.event_log.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        self.event_log.setWordWrap(True)
        self.event_log.setMinimumHeight(140)
        layout.addWidget(self.event_log, 1)

    # --- Acciones ---

    def _on_connect_clicked(self, platform: str):
        w = self._widgets.get(platform)
        if not w:
            return
        username = w["input"].text().strip().lstrip("@#")
        if not username:
            w["state"].setText("Estado: Introduce un usuario o canal")
            w["state"].setStyleSheet("color: #f44336; font-size: 12px;")
            return

        self._usernames[platform] = username
        w["connect"].setEnabled(False)
        asyncio.ensure_future(self._do_connect(platform, username))

    async def _do_connect(self, platform: str, username: str):
        w = self._widgets.get(platform)
        try:
            ok = await self.provider_manager.connect_platform(platform, username)
            if not ok and w:
                w["connect"].setEnabled(True)
        except Exception as e:
            if w:
                w["connect"].setEnabled(True)
                w["state"].setText(f"Estado: Error - {e}")
                w["state"].setStyleSheet("color: #f44336; font-size: 12px;")

    def _on_disconnect_clicked(self, platform: str):
        asyncio.ensure_future(self._do_disconnect(platform))

    async def _do_disconnect(self, platform: str):
        await self.provider_manager.disconnect_platform(platform)
        if not self.provider_manager.any_connected() and self.tts_manager:
            try:
                self.tts_manager.clear_queue()
                self.tts_manager.stop_speaking()
            except Exception:
                pass

    # --- Señales ---

    def _on_platform_state(self, platform: str, state: str):
        w = self._widgets.get(platform)
        if w:
            text, color = STATE_LABELS.get(state, (state, "#bfbfbf"))
            w["state"].setText(f"Estado: {text}")
            w["state"].setStyleSheet(f"color: {color}; font-size: 12px;")
            if state in ("conectando", "conectado"):
                w["connect"].setEnabled(False)
                w["disconnect"].setEnabled(True)
                w["input"].setEnabled(False)
            else:
                w["connect"].setEnabled(True)
                w["disconnect"].setEnabled(False)
                w["input"].setEnabled(True)

        connected = self.provider_manager.get_connected_platforms()
        if connected:
            summary = ", ".join(f"{p.upper()}: {self._usernames.get(p, '')}" for p in connected)
            self.connection_username_changed.emit(summary)
            self.connection_state_changed.emit("conectado")
        else:
            self.connection_username_changed.emit("")
            if state == "conectando":
                self.connection_state_changed.emit("conectando")
            else:
                self.connection_state_changed.emit(state)

    def _on_event(self, event: dict):
        self.event_received.emit(event)

        platform = (event.get("platform") or "").upper()
        prefix = f"[{platform}] " if platform else ""
        ev_type = event.get("type", "?")
        username = event.get("username", "")
        msg = event.get("message", "") or ""
        gift_name = event.get("gift_name", "") or ""
        gift_count = event.get("gift_count")
        likes = event.get("likes_count")

        if ev_type == "comment":
            line = f"{prefix}[CHAT] {username}: {msg}"
        elif ev_type == "gift":
            line = f"{prefix}[GIFT] {username} envió {gift_name} x{gift_count}"
        elif ev_type == "like":
            line = f"{prefix}[LIKE] {username} dio {likes} likes"
        elif ev_type == "follower":
            line = f"{prefix}[FOLLOW] {username} te siguió"
        elif ev_type == "share":
            line = f"{prefix}[SHARE] {username} compartió"
        elif ev_type == "subscription":
            line = f"{prefix}[SUB] {username} se suscribió ({gift_count}m)"
        elif ev_type == "raid":
            line = f"{prefix}[RAID] {username} trajo {gift_count} viewers"
        elif ev_type == "cheer":
            line = f"{prefix}[BITS] {username} envió {gift_count} bits: {msg}"
        else:
            line = f"{prefix}[{ev_type.upper()}] {username}"

        current = self.event_log.text()
        if current == "Esperando eventos...":
            current = ""
        lines = current.split("\n") if current else []
        lines.append(line)
        lines = lines[-20:]
        self.event_log.setText("\n".join(lines))

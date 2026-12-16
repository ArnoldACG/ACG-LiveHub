"""Página de Conexión TikTok LIVE - Fase 12.

Integra la UI con TikTokProvider (qasync).
Emite signals para que main_window actualice el top bar.
Al desconectar, limpia la cola TTS y detiene la reproducción.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QFrame
)
from PySide6.QtCore import Qt, Signal

from app.providers.tiktok.tiktok_provider import TikTokProvider


class ConnectionPage(QWidget):
    """Página de conexión con TikTok LIVE."""

    connection_state_changed = Signal(str)
    connection_username_changed = Signal(str)
    event_received = Signal(dict)

    def __init__(self, tts_manager=None, parent=None):
        super().__init__(parent)
        self.provider = TikTokProvider()
        self.tts_manager = tts_manager
        self._is_connecting = False
        self._current_username = ""

        self.provider.connection_state_changed.connect(self._on_state)
        self.provider.event_received.connect(self._on_event)

        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 40, 40, 40)
        layout.setSpacing(15)

        title = QLabel("Conexión a TikTok LIVE")
        title.setStyleSheet("color: #e0e0e0; font-size: 22px; font-weight: bold;")
        layout.addWidget(title)

        desc = QLabel("Introduce el nombre de usuario de la transmisión (sin @).")
        desc.setStyleSheet("color: #bfbfbf; font-size: 13px;")
        layout.addWidget(desc)

        row = QHBoxLayout()

        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("ej: midonadofan")
        self.username_input.setFixedHeight(36)
        self.username_input.returnPressed.connect(self._on_connect_clicked)
        row.addWidget(self.username_input, 1)

        self.connect_btn = QPushButton("Conectar")
        self.connect_btn.setFixedHeight(36)
        self.connect_btn.setFixedWidth(120)
        self.connect_btn.clicked.connect(self._on_connect_clicked)
        row.addWidget(self.connect_btn)

        self.disconnect_btn = QPushButton("Desconectar")
        self.disconnect_btn.setFixedHeight(36)
        self.disconnect_btn.setFixedWidth(120)
        self.disconnect_btn.clicked.connect(self._on_disconnect_clicked)
        self.disconnect_btn.setEnabled(False)
        row.addWidget(self.disconnect_btn)

        layout.addLayout(row)

        self.state_label = QLabel("Estado: Desconectado")
        self.state_label.setStyleSheet("color: #bfbfbf; font-size: 14px;")
        layout.addWidget(self.state_label)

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
        self.event_log.setMinimumHeight(200)
        layout.addWidget(self.event_log, 1)

    # --- Handlers de UI ---

    def _on_connect_clicked(self):
        if self._is_connecting:
            return
        username = self.username_input.text().strip()
        if not username:
            self.state_label.setText("Estado: Introduce un username")
            self.state_label.setStyleSheet("color: #f44336; font-size: 14px;")
            return
        if username.startswith("@"):
            username = username[1:]

        self._current_username = username
        self._is_connecting = True
        self.connect_btn.setEnabled(False)

        import asyncio
        asyncio.ensure_future(self._do_connect(username))

    async def _do_connect(self, username: str):
        try:
            ok = await self.provider.start(username)
            if not ok:
                self._is_connecting = False
                self.connect_btn.setEnabled(True)
        except Exception as e:
            self._is_connecting = False
            self.connect_btn.setEnabled(True)
            self.state_label.setText(f"Estado: Error - {e}")

    def _on_disconnect_clicked(self):
        import asyncio
        asyncio.ensure_future(self._do_disconnect())

    async def _do_disconnect(self):
        if self.tts_manager:
            try:
                self.tts_manager.clear_queue()
                self.tts_manager.stop_speaking()
            except Exception:
                pass
        await self.provider.stop()

    # --- Handlers de señales del provider ---

    def _on_state(self, state: str):
        self._is_connecting = (state == "conectando")

        if state == "conectando":
            self.state_label.setText("Estado: Conectando...")
            self.state_label.setStyleSheet("color: #ff9800; font-size: 14px;")
            self.connect_btn.setEnabled(False)
            self.disconnect_btn.setEnabled(True)
            self.username_input.setEnabled(False)

        elif state == "conectado":
            self.state_label.setText("Estado: Conectado")
            self.state_label.setStyleSheet("color: #4caf50; font-size: 14px;")
            self.connect_btn.setEnabled(False)
            self.disconnect_btn.setEnabled(True)
            self.username_input.setEnabled(False)
            self.connection_username_changed.emit(self._current_username)

        elif state == "desconectado":
            self.state_label.setText("Estado: Desconectado")
            self.state_label.setStyleSheet("color: #bfbfbf; font-size: 14px;")
            self.connect_btn.setEnabled(True)
            self.disconnect_btn.setEnabled(False)
            self.username_input.setEnabled(True)
            self.connection_username_changed.emit("")
            if self.tts_manager:
                try:
                    self.tts_manager.clear_queue()
                    self.tts_manager.stop_speaking()
                except Exception:
                    pass

        elif state == "stream_offline":
            self.state_label.setText("Estado: El streamer no está en vivo")
            self.state_label.setStyleSheet("color: #f44336; font-size: 14px;")
            self.connect_btn.setEnabled(True)
            self.disconnect_btn.setEnabled(False)
            self.username_input.setEnabled(True)
            self.connection_username_changed.emit("")
            if self.tts_manager:
                try:
                    self.tts_manager.clear_queue()
                    self.tts_manager.stop_speaking()
                except Exception:
                    pass

        elif state == "transmision_finalizada":
            self.state_label.setText("Estado: Transmisión finalizada")
            self.state_label.setStyleSheet("color: #ff9800; font-size: 14px;")
            self.connect_btn.setEnabled(True)
            self.disconnect_btn.setEnabled(False)
            self.username_input.setEnabled(True)
            self.connection_username_changed.emit("")
            if self.tts_manager:
                try:
                    self.tts_manager.clear_queue()
                    self.tts_manager.stop_speaking()
                except Exception:
                    pass

        elif state == "error":
            self.state_label.setText("Estado: Error")
            self.state_label.setStyleSheet("color: #f44336; font-size: 14px;")
            self.connect_btn.setEnabled(True)
            self.disconnect_btn.setEnabled(False)
            self.username_input.setEnabled(True)
            self.connection_username_changed.emit("")

        elif state == "device_blocked":
            self.state_label.setText("Estado: Bloqueado por TikTok (espera unos minutos)")
            self.state_label.setStyleSheet("color: #f44336; font-size: 14px;")
            self.connect_btn.setEnabled(True)
            self.disconnect_btn.setEnabled(False)
            self.username_input.setEnabled(True)
            self.connection_username_changed.emit("")

        self.connection_state_changed.emit(state)

    def _on_event(self, event: dict):
        self.event_received.emit(event)

        ev_type = event.get("type", "?")
        username = event.get("username", "")
        msg = event.get("message", "") or ""
        gift_name = event.get("gift_name", "") or ""
        gift_count = event.get("gift_count")
        likes = event.get("likes_count")

        if ev_type == "comment":
            line = f"[CHAT] {username}: {msg}"
        elif ev_type == "gift":
            line = f"[GIFT] {username} envió {gift_name} x{gift_count}"
        elif ev_type == "like":
            line = f"[LIKE] {username} dio {likes} likes"
        elif ev_type == "follower":
            line = f"[FOLLOW] {username} te siguió"
        elif ev_type == "share":
            line = f"[SHARE] {username} compartió"
        else:
            line = f"[{ev_type.upper()}] {username}"

        current = self.event_log.text()
        if current == "Esperando eventos...":
            current = ""
        lines = current.split("\n") if current else []
        lines.append(line)
        lines = lines[-20:]
        self.event_log.setText("\n".join(lines))
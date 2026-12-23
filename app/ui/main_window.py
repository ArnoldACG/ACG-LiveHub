"""MainWindow principal de ACG LIVEHUB - Fase 13.

Crea todos los servicios globales e integra HomePage, StatisticsPage, SettingsPage.
Carga el tema de SQLite y permite cambiarlo en caliente.
"""

import sys
import asyncio
import logging
import os
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QStackedWidget
)

from app.ui.components.sidebar import Sidebar
from app.ui.components.top_bar import TopBar
from app.ui.components.status_bar import StatusBar
from app.ui.pages.placeholder_page import PlaceholderPage
from app.ui.pages.home_page import HomePage
from app.ui.pages.connection_page import ConnectionPage
from app.ui.pages.chat_page import ChatPage
from app.ui.pages.voices_page import VoicesPage
from app.ui.pages.sounds_page import SoundsPage
from app.ui.pages.alerts_page import AlertsPage
from app.ui.pages.automation_page import AutomationPage
from app.ui.pages.overlays_page import OverlaysPage
from app.ui.pages.statistics_page import StatisticsPage
from app.ui.pages.settings_page import SettingsPage
from app.ui.pages.timer_page import TimerPage
from app.tts.tts_manager import TtsManager
from app.database.database import Database
from app.alerts.sound_manager import SoundManager
from app.alerts.alert_manager import AlertManager
from app.automation.action_manager import ActionManager
from app.automation.rule_engine import RuleEngine
from app.overlays.overlay_server import OverlayServer
from app.core.stats_manager import StatsManager
from app.core.timer_manager import TimerManager
from app.providers.provider_manager import ProviderManager
from app.providers.tiktok.tiktok_provider import TikTokProvider
from app.providers.twitch.twitch_provider import TwitchProvider
from app.providers.kick.kick_provider import KickProvider
from app.utils.paths import get_resource_path

logger = logging.getLogger(__name__)


class MainWindow(QMainWindow):
    """Ventana principal con distribución completa."""

    MODULES = [
        "INICIO", "CONEXIÓN", "CHAT", "VOCES", "ALERTAS",
        "SONIDOS", "AUTOMATIZACIONES", "OVERLAYS", "ESTADÍSTICAS",
        "CONFIGURACIÓN", "CRONÓMETRO"
    ]

    def __init__(self):
        super().__init__()
        self.setWindowTitle("ACG LIVEHUB")
        self.resize(1200, 800)

        self._current_streamer = ""

        # Servicios globales (database primero, para leer el tema)
        self.database = Database()
        self.tts_manager = TtsManager(database=self.database)
        self.sound_manager = SoundManager()
        self.alert_manager = AlertManager(
            sound_manager=self.sound_manager,
            database=self.database,
        )
        self.action_manager = ActionManager(
            tts_manager=self.tts_manager,
            sound_manager=self.sound_manager,
            alert_manager=self.alert_manager,
        )
        self.rule_engine = RuleEngine(
            database=self.database,
            action_manager=self.action_manager,
        )
        self.overlay_server = OverlayServer(host="127.0.0.1", port=8080)
        self.stats_manager = StatsManager(database=self.database)
        self.timer_manager = TimerManager(database=self.database)
        self.timer_manager.time_updated.connect(self._send_to_overlay)
        self.timer_manager.time_updated.emit(self.timer_manager.get_state())
        self.provider_manager = ProviderManager()
        self.provider_manager.register_provider("tiktok", TikTokProvider())
        self.provider_manager.register_provider("twitch", TwitchProvider())
        self.provider_manager.register_provider("kick", KickProvider())
        self.provider_manager.any_connected_changed.connect(self._on_any_connected_changed)

        # Cargar tema (ya podemos leer de SQLite)
        self._load_stylesheet()

        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self.sidebar = Sidebar()
        main_layout.addWidget(self.sidebar)

        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)

        self.top_bar = TopBar()
        content_layout.addWidget(self.top_bar)

        self.stack = QStackedWidget()
        content_layout.addWidget(self.stack, 1)

        self.home_page = HomePage(stats_manager=self.stats_manager)
        self.home_page.navigate_to.connect(self._set_page)

        self.connection_page = ConnectionPage(
            tts_manager=self.tts_manager,
            provider_manager=self.provider_manager,
        )
        self.connection_page.connection_state_changed.connect(self._on_connection_state)
        self.connection_page.connection_username_changed.connect(self._on_connection_username)
        self.connection_page.connection_state_changed.connect(self.tts_manager.on_connection_state)

        self.chat_page = ChatPage(tts_manager=self.tts_manager, database=self.database)
        self.provider_manager.event_received.connect(self.chat_page.on_event)

        self.voices_page = VoicesPage(tts_manager=self.tts_manager, database=self.database)
        self.sounds_page = SoundsPage(sound_manager=self.sound_manager)
        self.alerts_page = AlertsPage(
            alert_manager=self.alert_manager,
            sound_manager=self.sound_manager,
        )
        self.automation_page = AutomationPage(
            rule_engine=self.rule_engine,
            database=self.database,
            sound_manager=self.sound_manager,
        )
        self.overlays_page = OverlaysPage(
            overlay_server=self.overlay_server,
            database=self.database,
        )
        self.statistics_page = StatisticsPage(stats_manager=self.stats_manager)
        self.settings_page = SettingsPage(
            database=self.database,
            tts_manager=self.tts_manager,
            alert_manager=self.alert_manager,
        )
        self.settings_page.theme_changed.connect(self._load_stylesheet)
        self.timer_page = TimerPage(
            timer_manager=self.timer_manager,
            overlay_server=self.overlay_server,
        )

        self.provider_manager.event_received.connect(self.alert_manager.on_event)
        self.provider_manager.event_received.connect(self.rule_engine.on_event)
        self.provider_manager.event_received.connect(self._send_to_overlay)
        self.provider_manager.event_received.connect(self.stats_manager.on_event)
        self.provider_manager.event_received.connect(self.timer_manager.on_event)

        self.pages = {}
        for idx, name in enumerate(self.MODULES):
            if idx == 0:
                self.pages[idx] = self.home_page
            elif idx == 1:
                self.pages[idx] = self.connection_page
            elif idx == 2:
                self.pages[idx] = self.chat_page
            elif idx == 3:
                self.pages[idx] = self.voices_page
            elif idx == 4:
                self.pages[idx] = self.alerts_page
            elif idx == 5:
                self.pages[idx] = self.sounds_page
            elif idx == 6:
                self.pages[idx] = self.automation_page
            elif idx == 7:
                self.pages[idx] = self.overlays_page
            elif idx == 8:
                self.pages[idx] = self.statistics_page
            elif idx == 9:
                self.pages[idx] = self.settings_page
            elif idx == 10:
                self.pages[idx] = self.timer_page
            else:
                self.pages[idx] = PlaceholderPage(f"{name} - En desarrollo")
            self.stack.addWidget(self.pages[idx])

        self.status_bar = StatusBar()
        content_layout.addWidget(self.status_bar)

        main_layout.addWidget(content, 1)

        self.sidebar.module_selected.connect(self._set_page)
        self.sidebar.buttons[0].setChecked(True)

        self.selected_module = 0
        self.stack.setCurrentIndex(0)

        try:
            asyncio.ensure_future(self.overlay_server.start())
        except Exception as e:
            logger.error("Error arrancando overlay server: %s", e)
            print(f"[MainWindow] error arrancando overlay server: {e}")

        logger.info("MainWindow inicializada")

    def _load_stylesheet(self, theme_file=None):
        """Carga el QSS del tema indicado o el guardado en SQLite."""
        if theme_file is None:
            theme_file = "main.qss"
            try:
                theme_file = self.database.get_setting("theme", "main.qss")
            except Exception:
                pass
        qss_path = get_resource_path(os.path.join("app", "ui", "styles", theme_file))
        try:
            with open(qss_path, "r", encoding="utf-8") as f:
                self.setStyleSheet(f.read())
        except FileNotFoundError:
            pass

    def _set_page(self, module_idx: int):
        if 0 <= module_idx < self.stack.count():
            self.stack.setCurrentIndex(module_idx)
        self.selected_module = module_idx

    def _on_any_connected_changed(self, any_connected: bool):
        if any_connected and self.stats_manager:
            connected = self.provider_manager.get_connected_platforms()
            label = self._current_streamer or ", ".join(connected)
            self.stats_manager.start_session(label)
        elif not any_connected and self.stats_manager:
            self.stats_manager.end_session()

    def _on_connection_state(self, state: str):
        if hasattr(self.top_bar, "status_label") and hasattr(self.top_bar, "status_indicator"):
            colors = {
                "conectando": "#ff9800",
                "conectado": "#4caf50",
                "desconectado": "#f44336",
                "stream_offline": "#f44336",
                "transmision_finalizada": "#ff9800",
                "error": "#f44336",
                "device_blocked": "#f44336",
            }
            labels = {
                "conectando": "Conectando...",
                "conectado": "Conectado",
                "desconectado": "Desconectado",
                "stream_offline": "Stream offline",
                "transmision_finalizada": "Transmisión finalizada",
                "error": "Error",
                "device_blocked": "Bloqueado por TikTok",
            }
            self.top_bar.status_indicator.setStyleSheet(
                f"background-color: {colors.get(state, '#bfbfbf')}; border-radius: 6;"
            )
            self.top_bar.status_label.setText(labels.get(state, state))

        if hasattr(self.home_page, "session_status"):
            labels_home = {
                "conectando": "Conectando...",
                "conectado": "Conectado",
                "desconectado": "Desconectado",
                "stream_offline": "Stream offline",
                "transmision_finalizada": "Transmisión finalizada",
                "error": "Error",
                "device_blocked": "Bloqueado por TikTok",
            }
            self.home_page.session_status.setText(labels_home.get(state, state))

    def _on_connection_username(self, username: str):
        self._current_streamer = username
        if hasattr(self.top_bar, "user_label"):
            if username:
                self.top_bar.user_label.setText(f"Conectado: {username}")
            else:
                self.top_bar.user_label.setText("Ningún usuario conectado")
        if hasattr(self.home_page, "session_user"):
            self.home_page.session_user.setText(username or "—")

    def _send_to_overlay(self, event: dict):
        try:
            asyncio.ensure_future(self.overlay_server.broadcast(event))
        except Exception:
            pass

    def closeEvent(self, event):
        logger.info("MainWindow cerrando...")
        try:
            self.stats_manager.end_session()
            self.timer_manager.shutdown()
            self.tts_manager.shutdown()
            self.database.close()
            try:
                asyncio.ensure_future(self.provider_manager.disconnect_all())
                asyncio.ensure_future(self.overlay_server.stop())
            except Exception:
                pass
        except Exception as e:
            logger.error("Error en closeEvent: %s", e)
        super().closeEvent(event)
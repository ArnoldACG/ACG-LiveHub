"""Página de INICIO - Fase 13.

Dashboard con resumen de sesión, botones rápidos, donaciones y enlaces.
"""

import os
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QGroupBox,
    QGridLayout
)
from PySide6.QtCore import Qt, Signal, QUrl
from PySide6.QtGui import QDesktopServices, QGuiApplication, QPixmap

from app.utils.paths import get_resource_path
from app.utils.version import VERSION


class HomePage(QWidget):
    """Página de inicio con dashboard."""

    navigate_to = Signal(int)

    def __init__(self, stats_manager=None, parent=None):
        super().__init__(parent)
        self.stats_manager = stats_manager
        self._build_ui()

        if self.stats_manager is not None:
            self.stats_manager.stats_changed.connect(self._on_stats_changed)

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)

        header = QHBoxLayout()

        self.logo_label = QLabel()
        logo_path = get_resource_path(os.path.join("assets", "icons", "acg_livehub.png"))
        if os.path.isfile(logo_path):
            pixmap = QPixmap(logo_path)
            pixmap = pixmap.scaled(64, 64, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self.logo_label.setPixmap(pixmap)
            self.logo_label.setFixedSize(64, 64)
        header.addWidget(self.logo_label)

        title_layout = QVBoxLayout()
        title = QLabel("ACG LiveHub")
        title.setStyleSheet("color: #e0e0e0; font-size: 26px; font-weight: bold;")
        title_layout.addWidget(title)

        subtitle = QLabel(f"Notificaciones e interacción para TikTok LIVE  ·  v{VERSION}")
        subtitle.setStyleSheet("color: #bfbfbf; font-size: 14px;")
        title_layout.addWidget(subtitle)
        header.addLayout(title_layout)

        header.addStretch(1)
        layout.addLayout(header)

        summary_box = QGroupBox("Sesión actual")
        summary_layout = QGridLayout(summary_box)

        self.session_status = QLabel("Desconectado")
        self.session_status.setStyleSheet("color: #bfbfbf; font-size: 14px;")
        summary_layout.addWidget(QLabel("Estado:"), 0, 0)
        summary_layout.addWidget(self.session_status, 0, 1)

        self.session_user = QLabel("—")
        self.session_user.setStyleSheet("color: #bfbfbf; font-size: 14px;")
        summary_layout.addWidget(QLabel("Usuario:"), 1, 0)
        summary_layout.addWidget(self.session_user, 1, 1)

        self.session_events = QLabel("0")
        self.session_events.setStyleSheet("color: #81c784; font-size: 16px; font-weight: bold;")
        summary_layout.addWidget(QLabel("Eventos totales:"), 0, 2)
        summary_layout.addWidget(self.session_events, 0, 3)

        self.session_comments = QLabel("0")
        self.session_comments.setStyleSheet("color: #81c784; font-size: 16px; font-weight: bold;")
        summary_layout.addWidget(QLabel("Comentarios:"), 1, 2)
        summary_layout.addWidget(self.session_comments, 1, 3)

        layout.addWidget(summary_box)

        quick_box = QGroupBox("Accesos rápidos")
        quick_layout = QHBoxLayout(quick_box)

        btn_conn = QPushButton("Ir a Conexión")
        btn_conn.clicked.connect(lambda: self.navigate_to.emit(1))
        quick_layout.addWidget(btn_conn)

        btn_chat = QPushButton("Ir a Chat")
        btn_chat.clicked.connect(lambda: self.navigate_to.emit(2))
        quick_layout.addWidget(btn_chat)

        btn_alerts = QPushButton("Ir a Alertas")
        btn_alerts.clicked.connect(lambda: self.navigate_to.emit(4))
        quick_layout.addWidget(btn_alerts)

        btn_overlays = QPushButton("Ir a Overlays")
        btn_overlays.clicked.connect(lambda: self.navigate_to.emit(7))
        quick_layout.addWidget(btn_overlays)

        quick_layout.addStretch(1)
        layout.addWidget(quick_box)

        donate_box = QGroupBox("Apoya al creador")
        donate_layout = QVBoxLayout(donate_box)

        donate_text = QLabel(
            "ACG LiveHub es gratis y de código abierto. "
            "Si te gusta y quieres apoyar el desarrollo, considera hacer una donación voluntaria."
        )
        donate_text.setStyleSheet("color: #bfbfbf; font-size: 13px;")
        donate_text.setWordWrap(True)
        donate_layout.addWidget(donate_text)

        btn_row = QHBoxLayout()
        self.donate_btn = QPushButton("☕ Apóyame en Ko-fi")
        self.donate_btn.setFixedHeight(36)
        self.donate_btn.setStyleSheet(
            "QPushButton { background-color: #ae81ff; color: #ffffff; "
            "border: none; border-radius: 4px; padding: 8px 16px; font-weight: bold; } "
            "QPushButton:hover { background-color: #ce91d8; }"
        )
        self.donate_btn.clicked.connect(self._on_donate)
        btn_row.addWidget(self.donate_btn)

        self.github_btn = QPushButton("Ver en GitHub")
        self.github_btn.setFixedHeight(36)
        self.github_btn.clicked.connect(self._on_github)
        btn_row.addWidget(self.github_btn)

        self.copy_link_btn = QPushButton("Copiar enlace")
        self.copy_link_btn.setFixedHeight(36)
        self.copy_link_btn.clicked.connect(self._on_copy_link)
        btn_row.addWidget(self.copy_link_btn)

        btn_row.addStretch(1)
        donate_layout.addLayout(btn_row)

        self.donate_status = QLabel("")
        self.donate_status.setStyleSheet("color: #81c784; font-size: 12px;")
        donate_layout.addWidget(self.donate_status)

        layout.addWidget(donate_box)

        layout.addStretch(1)

    def _on_donate(self):
        url = "https://ko-fi.com/arnoldacg"
        QDesktopServices.openUrl(QUrl(url))
        self.donate_status.setText(f"Abriendo {url}")

    def _on_github(self):
        url = "https://github.com/ArnoldACG/ACG-LiveHub"
        QDesktopServices.openUrl(QUrl(url))
        self.donate_status.setText(f"Abriendo {url}")

    def _on_copy_link(self):
        url = "https://ko-fi.com/arnoldacg"
        QGuiApplication.clipboard().setText(url)
        self.donate_status.setText("Enlace copiado al portapapeles")

    def _on_stats_changed(self, counters: dict):
        self.session_events.setText(str(counters.get("total", 0)))
        self.session_comments.setText(str(counters.get("comments", 0)))
"""Página de OVERLAYS - Fase 10.

Tres overlays separados:
- Notificaciones (follower + gift + share con checkboxes y duración)
- Likes
- Chat

Los checkboxes vienen desmarcados por defecto y la selección se persiste en SQLite.
"""

import asyncio
import json
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QGroupBox, QCheckBox, QSpinBox
)
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices, QGuiApplication


class OverlaysPage(QWidget):
    """Página de configuración de overlays."""

    def __init__(self, overlay_server=None, database=None, parent=None):
        super().__init__(parent)
        self.overlay_server = overlay_server
        self.database = database
        self._build_ui()
        self._load_selection()
        self._update_urls()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(10)

        title = QLabel("Overlays")
        title.setStyleSheet("color: #e0e0e0; font-size: 22px; font-weight: bold;")
        layout.addWidget(title)

        desc = QLabel("Añade estas URLs como Browser Source en OBS o TikTok LIVE Studio.")
        desc.setStyleSheet("color: #bfbfbf; font-size: 13px;")
        layout.addWidget(desc)

        # --- Notificaciones ---
        notif_box = QGroupBox("Notificaciones (follower, gift, share)")
        notif_box.setStyleSheet(
            "QGroupBox { color: #bfbfbf; border: 1px solid #3e3e42; "
            "border-radius: 4px; margin-top: 10px; padding-top: 10px; } "
            "QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 5px; }"
        )
        notif_layout = QVBoxLayout(notif_box)

        checks_row = QHBoxLayout()
        self.check_follower = QCheckBox("Follower")
        self.check_gift = QCheckBox("Gift")
        self.check_share = QCheckBox("Share")
        for cb in (self.check_follower, self.check_gift, self.check_share):
            cb.setChecked(False)   # ← desmarcados por defecto
            cb.setStyleSheet("color: #e0e0e0;")
            cb.stateChanged.connect(self._on_selection_changed)
            checks_row.addWidget(cb)
        checks_row.addStretch(1)
        notif_layout.addLayout(checks_row)

        duration_row = QHBoxLayout()
        duration_label = QLabel("Duración (ms):")
        duration_label.setStyleSheet("color: #bfbfbf;")
        duration_row.addWidget(duration_label)
        self.duration_spin = QSpinBox()
        self.duration_spin.setRange(500, 10000)
        self.duration_spin.setSingleStep(500)
        self.duration_spin.setValue(3000)
        self.duration_spin.setStyleSheet("background-color: #2d2d30; color: #e0e0e0; padding: 4px;")
        self.duration_spin.valueChanged.connect(self._update_urls)
        duration_row.addWidget(self.duration_spin)
        duration_row.addStretch(1)
        notif_layout.addLayout(duration_row)

        url_row = QHBoxLayout()
        self.notif_url = QLineEdit()
        self.notif_url.setReadOnly(True)
        self.notif_url.setStyleSheet("background-color: #2d2d30; color: #81c784; padding: 6px;")
        url_row.addWidget(self.notif_url, 1)

        self.notif_copy = QPushButton("Copiar")
        self.notif_copy.clicked.connect(lambda: self._copy(self.notif_url))
        url_row.addWidget(self.notif_copy)

        self.notif_open = QPushButton("Abrir")
        self.notif_open.clicked.connect(lambda: self._open(self.notif_url))
        url_row.addWidget(self.notif_open)

        self.notif_test = QPushButton("Probar")
        self.notif_test.clicked.connect(self._test_notifications)
        url_row.addWidget(self.notif_test)

        notif_layout.addLayout(url_row)
        layout.addWidget(notif_box)

        # --- Likes ---
        like_box = QGroupBox("Likes")
        like_box.setStyleSheet(
            "QGroupBox { color: #bfbfbf; border: 1px solid #3e3e42; "
            "border-radius: 4px; margin-top: 10px; padding-top: 10px; } "
            "QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 5px; }"
        )
        like_layout = QHBoxLayout(like_box)

        self.like_url = QLineEdit()
        self.like_url.setReadOnly(True)
        self.like_url.setStyleSheet("background-color: #2d2d30; color: #81c784; padding: 6px;")
        like_layout.addWidget(self.like_url, 1)

        self.like_copy = QPushButton("Copiar")
        self.like_copy.clicked.connect(lambda: self._copy(self.like_url))
        like_layout.addWidget(self.like_copy)

        self.like_open = QPushButton("Abrir")
        self.like_open.clicked.connect(lambda: self._open(self.like_url))
        like_layout.addWidget(self.like_open)

        self.like_test = QPushButton("Probar")
        self.like_test.clicked.connect(self._test_like)
        like_layout.addWidget(self.like_test)

        layout.addWidget(like_box)

        # --- Chat ---
        chat_box = QGroupBox("Chat")
        chat_box.setStyleSheet(
            "QGroupBox { color: #bfbfbf; border: 1px solid #3e3e42; "
            "border-radius: 4px; margin-top: 10px; padding-top: 10px; } "
            "QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 5px; }"
        )
        chat_layout = QHBoxLayout(chat_box)

        self.chat_url = QLineEdit()
        self.chat_url.setReadOnly(True)
        self.chat_url.setStyleSheet("background-color: #2d2d30; color: #81c784; padding: 6px;")
        chat_layout.addWidget(self.chat_url, 1)

        self.chat_copy = QPushButton("Copiar")
        self.chat_copy.clicked.connect(lambda: self._copy(self.chat_url))
        chat_layout.addWidget(self.chat_copy)

        self.chat_open = QPushButton("Abrir")
        self.chat_open.clicked.connect(lambda: self._open(self.chat_url))
        chat_layout.addWidget(self.chat_open)

        self.chat_test = QPushButton("Probar")
        self.chat_test.clicked.connect(self._test_chat)
        chat_layout.addWidget(self.chat_test)

        layout.addWidget(chat_box)

        # Estado del servidor
        self.status_label = QLabel("")
        self.status_label.setStyleSheet("color: #81c784; font-size: 12px;")
        layout.addWidget(self.status_label)

        layout.addStretch(1)

    def _load_selection(self):
        """Carga la selección de overlays desde SQLite."""
        if not self.database:
            return
        try:
            enabled = self.database.get_overlays_enabled()
            self.check_follower.blockSignals(True)
            self.check_gift.blockSignals(True)
            self.check_share.blockSignals(True)
            self.check_follower.setChecked(bool(enabled.get("follower", False)))
            self.check_gift.setChecked(bool(enabled.get("gift", False)))
            self.check_share.setChecked(bool(enabled.get("share", False)))
            self.check_follower.blockSignals(False)
            self.check_gift.blockSignals(False)
            self.check_share.blockSignals(False)
        except Exception as e:
            print(f"[OverlaysPage] error cargando selección: {e}")

    def _on_selection_changed(self):
        """Guarda la selección en SQLite y actualiza URLs."""
        if self.database:
            self.database.set_overlays_enabled(
                follower=self.check_follower.isChecked(),
                gift=self.check_gift.isChecked(),
                share=self.check_share.isChecked(),
            )
        self._update_urls()

    def _update_urls(self):
        if not self.overlay_server:
            return
        base = self.overlay_server.base_url

        active = []
        if self.check_follower.isChecked():
            active.append("follower")
        if self.check_gift.isChecked():
            active.append("gift")
        if self.check_share.isChecked():
            active.append("share")
        show = ",".join(active) if active else "none"
        duration = self.duration_spin.value()
        self.notif_url.setText(f"{base}/overlay/notifications?show={show}&duration={duration}")
        self.like_url.setText(f"{base}/overlay/like")
        self.chat_url.setText(f"{base}/overlay/chat")

    def _copy(self, line_edit: QLineEdit):
        QGuiApplication.clipboard().setText(line_edit.text())
        self.status_label.setText("URL copiada al portapapeles")

    def _open(self, line_edit: QLineEdit):
        QDesktopServices.openUrl(QUrl(line_edit.text()))

    def _test_notifications(self):
        if not self.overlay_server:
            return
        events = []
        if self.check_follower.isChecked():
            events.append({"type": "follower", "username": "test_user"})
        if self.check_gift.isChecked():
            events.append({"type": "gift", "username": "test_user", "gift_name": "Rosa", "gift_count": 1})
        if self.check_share.isChecked():
            events.append({"type": "share", "username": "test_user"})
        for ev in events:
            asyncio.ensure_future(self.overlay_server.broadcast(ev))
        self.status_label.setText(f"Enviados {len(events)} eventos de prueba")

    def _test_like(self):
        if not self.overlay_server:
            return
        asyncio.ensure_future(self.overlay_server.broadcast(
            {"type": "like", "username": "test_user", "likes_count": 10}
        ))
        self.status_label.setText("Evento de like enviado")

    def _test_chat(self):
        if not self.overlay_server:
            return
        asyncio.ensure_future(self.overlay_server.broadcast(
            {"type": "comment", "username": "test_user", "message": "Hola desde el overlay de chat"}
        ))
        self.status_label.setText("Evento de chat enviado")
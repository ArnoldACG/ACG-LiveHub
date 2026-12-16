"""Página de CONFIGURACIÓN - Fase 13.

Incluye botón "Restablecer valores predeterminados" y donaciones.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QGroupBox,
    QMessageBox, QFormLayout
)
from PySide6.QtCore import Qt, Signal, QUrl
from PySide6.QtGui import QDesktopServices


class SettingsPage(QWidget):
    """Página de configuración general."""

    settings_reset = Signal()

    def __init__(self, database=None, tts_manager=None, alert_manager=None, parent=None):
        super().__init__(parent)
        self.database = database
        self.tts_manager = tts_manager
        self.alert_manager = alert_manager
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(10)

        title = QLabel("Configuración")
        title.setStyleSheet("color: #e0e0e0; font-size: 22px; font-weight: bold;")
        layout.addWidget(title)

        desc = QLabel("Preferencias generales de la aplicación.")
        desc.setStyleSheet("color: #bfbfbf; font-size: 13px;")
        layout.addWidget(desc)

        info_box = QGroupBox("Información")
        info_form = QFormLayout(info_box)
        info_form.addRow("Versión:", QLabel("1.0 (Fase 13)"))
        info_form.addRow("Autor:", QLabel("ACG LIVEHUB"))
        layout.addWidget(info_box)

        donate_box = QGroupBox("Apoya al creador")
        donate_layout = QVBoxLayout(donate_box)

        donate_text = QLabel(
            "ACG LIVEHUB es gratis y de código abierto. "
            "Si te gusta, considera hacer una donación voluntaria."
        )
        donate_text.setStyleSheet("color: #bfbfbf; font-size: 12px;")
        donate_text.setWordWrap(True)
        donate_layout.addWidget(donate_text)

        self.donate_btn = QPushButton("☕ Apóyame en Ko-fi")
        self.donate_btn.setFixedHeight(36)
        self.donate_btn.clicked.connect(self._on_donate)
        donate_layout.addWidget(self.donate_btn)

        layout.addWidget(donate_box)

        reset_box = QGroupBox("Restablecer configuración")
        reset_layout = QVBoxLayout(reset_box)

        info_label = QLabel(
            "Restablece la configuración de TTS, alertas, filtros y overlays a los valores "
            "predeterminados. NO borra sonidos, voces, reglas ni historial."
        )
        info_label.setStyleSheet("color: #bfbfbf; font-size: 12px;")
        info_label.setWordWrap(True)
        reset_layout.addWidget(info_label)

        self.reset_btn = QPushButton("Restablecer valores predeterminados")
        self.reset_btn.setFixedHeight(36)
        self.reset_btn.setStyleSheet(
            "QPushButton { background-color: #f44336; color: #ffffff; "
            "border: none; border-radius: 4px; padding: 8px; font-weight: bold; } "
            "QPushButton:hover { background-color: #e57373; }"
        )
        self.reset_btn.clicked.connect(self._on_reset)
        reset_layout.addWidget(self.reset_btn)

        self.status_label = QLabel("")
        self.status_label.setStyleSheet("color: #81c784; font-size: 12px;")
        reset_layout.addWidget(self.status_label)

        layout.addWidget(reset_box)
        layout.addStretch(1)

    def _on_donate(self):
        url = "https://ko-fi.com/arnoldacg"
        QDesktopServices.openUrl(QUrl(url))

    def _on_reset(self):
        reply = QMessageBox.question(
            self, "Restablecer configuración",
            "¿Estás seguro? Se restablecerán TTS, alertas, filtros y overlays.\n\n"
            "NO se borran sonidos, voces, reglas ni historial.",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply != QMessageBox.Yes:
            return

        if self.database is None:
            return

        try:
            self.database.reset_to_defaults()
            if self.tts_manager is not None:
                self.tts_manager._load_from_db()
            if self.alert_manager is not None:
                self.alert_manager._load_configs()
            self.settings_reset.emit()
            self.status_label.setText("Configuración restablecida. Reinicia la app para aplicar cambios en la UI.")
        except Exception as e:
            self.status_label.setText(f"Error: {e}")
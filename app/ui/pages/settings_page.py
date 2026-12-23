"""Página de CONFIGURACIÓN - Fase 13.

Incluye selector de tema, botón "Restablecer valores predeterminados" y donaciones.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QGroupBox,
    QMessageBox, QFormLayout, QComboBox
)
from PySide6.QtCore import Qt, Signal, QUrl
from PySide6.QtGui import QDesktopServices

from app.utils.version import VERSION


THEMES = [
    ("main.qss", "Oscuro (violeta)"),
    ("main_blue.qss", "Oscuro (azul)"),
    ("main_green.qss", "Oscuro (verde)"),
    ("main_red.qss", "Oscuro (rojo)"),
    ("main_purple.qss", "Morado"),
]


class SettingsPage(QWidget):
    """Página de configuración general."""

    settings_reset = Signal()
    theme_changed = Signal(str)  # nombre del archivo QSS

    def __init__(self, database=None, tts_manager=None, alert_manager=None, parent=None):
        super().__init__(parent)
        self.database = database
        self.tts_manager = tts_manager
        self.alert_manager = alert_manager
        self._build_ui()
        self._load_theme()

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

        # --- Apariencia ---
        appearance_box = QGroupBox("Apariencia")
        appearance_form = QFormLayout(appearance_box)

        self.theme_combo = QComboBox()
        for file, name in THEMES:
            self.theme_combo.addItem(name, file)
        self.theme_combo.currentIndexChanged.connect(self._on_theme_changed)
        appearance_form.addRow("Tema:", self.theme_combo)

        layout.addWidget(appearance_box)

        # --- Información ---
        info_box = QGroupBox("Información")
        info_form = QFormLayout(info_box)
        info_form.addRow("Versión:", QLabel(f"v{VERSION}"))
        info_form.addRow("Autor:", QLabel("ArnoldACG"))
        info_form.addRow("Repositorio:", QLabel("github.com/ArnoldACG/ACG-LiveHub"))
        layout.addWidget(info_box)

        # --- Donaciones ---
        donate_box = QGroupBox("Apoya al creador")
        donate_layout = QVBoxLayout(donate_box)

        donate_text = QLabel(
            "ACG LiveHub es gratis y de código abierto. "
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

        # --- Reset ---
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

    def _load_theme(self):
        """Carga el tema guardado en SQLite."""
        if not self.database:
            return
        try:
            theme = self.database.get_setting("theme", "main.qss")
            for i in range(self.theme_combo.count()):
                if self.theme_combo.itemData(i) == theme:
                    self.theme_combo.blockSignals(True)
                    self.theme_combo.setCurrentIndex(i)
                    self.theme_combo.blockSignals(False)
                    break
        except Exception as e:
            print(f"[SettingsPage] error cargando tema: {e}")

    def _on_theme_changed(self, idx: int):
        theme = self.theme_combo.itemData(idx)
        if not theme:
            return
        if self.database:
            try:
                self.database.set_setting("theme", theme)
            except Exception as e:
                print(f"[SettingsPage] error guardando tema: {e}")
        self.theme_changed.emit(theme)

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
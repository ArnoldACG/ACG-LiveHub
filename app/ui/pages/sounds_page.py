"""Página de SONIDOS - Fase 7.

Biblioteca de sonidos: listar, importar, reproducir, eliminar.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QListWidget, QListWidgetItem,
    QPushButton, QFileDialog, QMessageBox, QDoubleSpinBox, QFormLayout, QGroupBox
)
from PySide6.QtCore import Qt


class SoundsPage(QWidget):
    """Página de biblioteca de sonidos."""

    def __init__(self, sound_manager=None, parent=None):
        super().__init__(parent)
        self.sound_manager = sound_manager
        self._build_ui()
        self._load_sounds()

        if self.sound_manager is not None:
            self.sound_manager.sounds_changed.connect(self._on_sounds_changed)

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(10)

        title = QLabel("Sonidos")
        title.setStyleSheet("color: #e0e0e0; font-size: 22px; font-weight: bold;")
        layout.addWidget(title)

        desc = QLabel("Biblioteca de sonidos para alertas. Formatos: WAV, MP3, OGG, FLAC.")
        desc.setStyleSheet("color: #bfbfbf; font-size: 13px;")
        layout.addWidget(desc)

        # Lista de sonidos
        self.sounds_list = QListWidget()
        self.sounds_list.setStyleSheet(
            "background-color: #1e1e1e; color: #e0e0e0; "
            "border: 1px solid #3e3e42; border-radius: 4px; "
            "font-size: 13px; padding: 4px;"
        )
        self.sounds_list.itemSelectionChanged.connect(self._on_selection_changed)
        layout.addWidget(self.sounds_list, 1)

        # Botones
        btn_row = QHBoxLayout()

        self.import_btn = QPushButton("Importar sonido")
        self.import_btn.setFixedHeight(34)
        self.import_btn.clicked.connect(self._on_import)
        btn_row.addWidget(self.import_btn)

        self.play_btn = QPushButton("Reproducir")
        self.play_btn.setFixedHeight(34)
        self.play_btn.clicked.connect(self._on_play)
        self.play_btn.setEnabled(False)
        btn_row.addWidget(self.play_btn)

        self.stop_btn = QPushButton("Detener")
        self.stop_btn.setFixedHeight(34)
        self.stop_btn.clicked.connect(self._on_stop)
        self.stop_btn.setEnabled(False)
        btn_row.addWidget(self.stop_btn)

        self.delete_btn = QPushButton("Eliminar")
        self.delete_btn.setFixedHeight(34)
        self.delete_btn.clicked.connect(self._on_delete)
        self.delete_btn.setEnabled(False)
        btn_row.addWidget(self.delete_btn)

        btn_row.addStretch(1)
        layout.addLayout(btn_row)

        # Volumen
        volume_box = QGroupBox("Volumen de reproducción")
        volume_box.setStyleSheet(
            "QGroupBox { color: #bfbfbf; border: 1px solid #3e3e42; "
            "border-radius: 4px; margin-top: 10px; padding-top: 10px; } "
            "QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 5px; }"
        )
        volume_form = QFormLayout(volume_box)

        self.volume_spin = QDoubleSpinBox()
        self.volume_spin.setRange(0.0, 1.0)
        self.volume_spin.setSingleStep(0.05)
        self.volume_spin.setValue(1.0)
        self.volume_spin.setDecimals(2)
        self.volume_spin.setStyleSheet("background-color: #2d2d30; color: #e0e0e0; padding: 4px;")
        self.volume_spin.valueChanged.connect(self._on_volume_changed)
        volume_form.addRow("Volumen:", self.volume_spin)

        layout.addWidget(volume_box)

    # --- Carga / eventos ---

    def _load_sounds(self):
        if not self.sound_manager:
            return
        sounds = self.sound_manager.list_sounds()
        self.sounds_list.clear()
        for s in sounds:
            item = QListWidgetItem(f"{s['name']}  ({s['file']})")
            item.setData(Qt.UserRole, s)
            self.sounds_list.addItem(item)

    def _on_sounds_changed(self, sounds: list):
        self._load_sounds()

    def _on_selection_changed(self):
        selected = self.sounds_list.selectedItems()
        has_selection = bool(selected)
        self.play_btn.setEnabled(has_selection)
        self.delete_btn.setEnabled(has_selection)

    def _on_volume_changed(self, value: float):
        if self.sound_manager:
            self.sound_manager.set_volume(value)

    # --- Handlers ---

    def _on_import(self):
        if not self.sound_manager:
            return
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Seleccionar archivo de sonido", "",
            "Audio (*.wav *.mp3 *.ogg *.flac)"
        )
        if not file_path:
            return
        if self.sound_manager.import_sound(file_path):
            QMessageBox.information(self, "Importar sonido", "Sonido importado.")
        else:
            QMessageBox.warning(self, "Importar sonido", "No se pudo importar (formato no soportado o error).")

    def _on_play(self):
        if not self.sound_manager:
            return
        selected = self.sounds_list.selectedItems()
        if not selected:
            return
        s = selected[0].data(Qt.UserRole)
        if s and self.sound_manager.play(s["file"], self.volume_spin.value()):
            self.stop_btn.setEnabled(True)

    def _on_stop(self):
        if self.sound_manager:
            self.sound_manager.stop()
            self.stop_btn.setEnabled(False)

    def _on_delete(self):
        if not self.sound_manager:
            return
        selected = self.sounds_list.selectedItems()
        if not selected:
            return
        s = selected[0].data(Qt.UserRole)
        if not s:
            return
        reply = QMessageBox.question(
            self, "Eliminar sonido",
            f"¿Eliminar '{s['name']}'? Se borrará el archivo {s['file']}.",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            if self.sound_manager.delete_sound(s["file"]):
                QMessageBox.information(self, "Eliminar sonido", "Sonido eliminado.")
            else:
                QMessageBox.warning(self, "Eliminar sonido", "No se pudo eliminar.")
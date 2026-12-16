"""Página de VOCES - Fase 5.

Selector de voz, sliders, probar voz, importar/eliminar voz,
dispositivo de salida, volumen global.
Persiste configuración en SQLite.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QComboBox, QPushButton,
    QGroupBox, QFormLayout, QDoubleSpinBox, QFileDialog, QMessageBox
)


class VoicesPage(QWidget):
    """Página de configuración de voces TTS."""

    def __init__(self, tts_manager=None, database=None, parent=None):
        super().__init__(parent)
        self.tts_manager = tts_manager
        self.database = database
        self._build_ui()
        self._load_voices()
        self._load_devices()
        self._load_from_db()

        if self.tts_manager is not None:
            self.tts_manager.voices_changed.connect(self._on_voices_changed)

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(10)

        title = QLabel("Voces")
        title.setStyleSheet("color: #e0e0e0; font-size: 22px; font-weight: bold;")
        layout.addWidget(title)

        # --- Selección de voz ---
        voice_box = QGroupBox("Voz")
        voice_box.setStyleSheet(
            "QGroupBox { color: #bfbfbf; border: 1px solid #3e3e42; "
            "border-radius: 4px; margin-top: 10px; padding-top: 10px; } "
            "QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 5px; }"
        )
        voice_form = QFormLayout(voice_box)

        self.voice_combo = QComboBox()
        self.voice_combo.setStyleSheet("background-color: #2d2d30; color: #e0e0e0; padding: 4px;")
        self.voice_combo.currentIndexChanged.connect(self._on_voice_changed)
        voice_form.addRow("Seleccionar voz:", self.voice_combo)

        self.voice_info = QLabel("")
        self.voice_info.setStyleSheet("color: #81c784; font-size: 12px;")
        voice_form.addRow("Info:", self.voice_info)

        # Botones importar/eliminar
        btn_row = QHBoxLayout()
        self.import_btn = QPushButton("Importar voz")
        self.import_btn.setFixedHeight(32)
        self.import_btn.clicked.connect(self._on_import_voice)
        btn_row.addWidget(self.import_btn)

        self.delete_btn = QPushButton("Eliminar voz")
        self.delete_btn.setFixedHeight(32)
        self.delete_btn.clicked.connect(self._on_delete_voice)
        btn_row.addWidget(self.delete_btn)
        btn_row.addStretch(1)
        voice_form.addRow("", btn_row)  # type: ignore

        layout.addWidget(voice_box)

        # --- Parámetros de voz ---
        params_box = QGroupBox("Parámetros")
        params_box.setStyleSheet(
            "QGroupBox { color: #bfbfbf; border: 1px solid #3e3e42; "
            "border-radius: 4px; margin-top: 10px; padding-top: 10px; } "
            "QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 5px; }"
        )
        params_form = QFormLayout(params_box)

        self.length_scale = QDoubleSpinBox()
        self.length_scale.setRange(0.5, 2.0)
        self.length_scale.setSingleStep(0.05)
        self.length_scale.setValue(1.3)
        self.length_scale.setDecimals(2)
        self.length_scale.setStyleSheet("background-color: #2d2d30; color: #e0e0e0; padding: 4px;")
        self.length_scale.valueChanged.connect(self._on_params_changed)
        params_form.addRow("Velocidad (length_scale):", self.length_scale)

        self.noise_scale = QDoubleSpinBox()
        self.noise_scale.setRange(0.0, 1.0)
        self.noise_scale.setSingleStep(0.05)
        self.noise_scale.setValue(0.3)
        self.noise_scale.setDecimals(2)
        self.noise_scale.setStyleSheet("background-color: #2d2d30; color: #e0e0e0; padding: 4px;")
        self.noise_scale.valueChanged.connect(self._on_params_changed)
        params_form.addRow("Tono (noise_scale):", self.noise_scale)

        self.noise_w = QDoubleSpinBox()
        self.noise_w.setRange(0.0, 1.0)
        self.noise_w.setSingleStep(0.05)
        self.noise_w.setValue(0.4)
        self.noise_w.setDecimals(2)
        self.noise_w.setStyleSheet("background-color: #2d2d30; color: #e0e0e0; padding: 4px;")
        self.noise_w.valueChanged.connect(self._on_params_changed)
        params_form.addRow("Claridad (noise_w):", self.noise_w)

        self.volume = QDoubleSpinBox()
        self.volume.setRange(0.0, 2.0)
        self.volume.setSingleStep(0.05)
        self.volume.setValue(1.0)
        self.volume.setDecimals(2)
        self.volume.setStyleSheet("background-color: #2d2d30; color: #e0e0e0; padding: 4px;")
        self.volume.valueChanged.connect(self._on_params_changed)
        params_form.addRow("Volumen:", self.volume)

        layout.addWidget(params_box)

        # --- Audio ---
        audio_box = QGroupBox("Audio")
        audio_box.setStyleSheet(
            "QGroupBox { color: #bfbfbf; border: 1px solid #3e3e42; "
            "border-radius: 4px; margin-top: 10px; padding-top: 10px; } "
            "QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 5px; }"
        )
        audio_form = QFormLayout(audio_box)

        self.volume_global = QDoubleSpinBox()
        self.volume_global.setRange(0.0, 2.0)
        self.volume_global.setSingleStep(0.05)
        self.volume_global.setValue(1.0)
        self.volume_global.setDecimals(2)
        self.volume_global.setStyleSheet("background-color: #2d2d30; color: #e0e0e0; padding: 4px;")
        self.volume_global.valueChanged.connect(self._on_global_volume_changed)
        audio_form.addRow("Volumen global:", self.volume_global)

        self.device_combo = QComboBox()
        self.device_combo.setStyleSheet("background-color: #2d2d30; color: #e0e0e0; padding: 4px;")
        self.device_combo.currentIndexChanged.connect(self._on_device_changed)
        audio_form.addRow("Dispositivo de salida:", self.device_combo)

        layout.addWidget(audio_box)

        # --- Botón de probar ---
        test_row = QHBoxLayout()
        self.test_btn = QPushButton("Probar voz")
        self.test_btn.setFixedHeight(36)
        self.test_btn.clicked.connect(self._on_test_voice)
        test_row.addWidget(self.test_btn)
        test_row.addStretch(1)
        layout.addLayout(test_row)

        layout.addStretch(1)

    # --- Carga de datos ---

    def _load_voices(self):
        if not self.tts_manager:
            return
        voices = self.tts_manager.list_voices()
        self.voice_combo.blockSignals(True)
        self.voice_combo.clear()
        for v in voices:
            self.voice_combo.addItem(v["name"], v)
        if voices:
            self._update_voice_info(voices[0])
        self.voice_combo.blockSignals(False)

    def _load_devices(self):
        if not self.tts_manager:
            return
        devices = self.tts_manager.list_output_devices()
        self.device_combo.blockSignals(True)
        self.device_combo.clear()
        self.device_combo.addItem("Por defecto del sistema", None)
        for d in devices:
            self.device_combo.addItem(d["name"], d["index"])
        self.device_combo.blockSignals(False)

    def _load_from_db(self):
        if not self.database or not self.tts_manager:
            return
        try:
            cfg = self.database.get_tts_config()

            if cfg.get("voice_model"):
                saved_name = cfg["voice_model"].replace("\\", "/").split("/")[-1].replace(".onnx", "")
                for i in range(self.voice_combo.count()):
                    v = self.voice_combo.itemData(i)
                    if v and v.get("name") == saved_name:
                        self.voice_combo.blockSignals(True)
                        self.voice_combo.setCurrentIndex(i)
                        self.voice_combo.blockSignals(False)
                        self.tts_manager.set_voice_model(v["model"])
                        self._update_voice_info(v)
                        break

            self.length_scale.setValue(cfg.get("length_scale", 1.3))
            self.noise_scale.setValue(cfg.get("noise_scale", 0.3))
            self.noise_w.setValue(cfg.get("noise_w", 0.4))
            self.volume.setValue(cfg.get("volume", 1.0))
            self.volume_global.setValue(cfg.get("global_volume", 1.0))

            # Seleccionar dispositivo guardado
            if cfg.get("output_device") is not None:
                idx = self.device_combo.findData(cfg["output_device"])
                if idx >= 0:
                    self.device_combo.blockSignals(True)
                    self.device_combo.setCurrentIndex(idx)
                    self.device_combo.blockSignals(False)
        except Exception as e:
            print(f"[VoicesPage] error cargando config: {e}")

    # --- Handlers ---

    def _on_voices_changed(self, voices: list):
        self._load_voices()

    def _on_voice_changed(self, idx: int):
        if idx < 0 or not self.tts_manager:
            return
        v = self.voice_combo.itemData(idx)
        if v:
            self._update_voice_info(v)
            self.tts_manager.set_voice_model(v["model"])

    def _update_voice_info(self, voice: dict):
        self.voice_info.setText(f"Modelo: {voice['name']} | Config: {'OK' if voice['has_config'] else 'FALTA'}")

    def _on_params_changed(self):
        if not self.tts_manager:
            return
        self.tts_manager.set_voice_param("length_scale", self.length_scale.value())
        self.tts_manager.set_voice_param("noise_scale", self.noise_scale.value())
        self.tts_manager.set_voice_param("noise_w", self.noise_w.value())
        self.tts_manager.set_voice_param("volume", self.volume.value())

    def _on_global_volume_changed(self, value: float):
        if self.tts_manager:
            self.tts_manager.set_global_volume(value)

    def _on_device_changed(self, idx: int):
        if not self.tts_manager:
            return
        device_index = self.device_combo.itemData(idx)
        self.tts_manager.set_output_device(device_index)

    def _on_test_voice(self):
        if not self.tts_manager:
            return
        import threading
        def _test():
            self.tts_manager.engine.speak("Hola, esta es una prueba de voz.")
        threading.Thread(target=_test, daemon=True).start()

    def _on_import_voice(self):
        if not self.tts_manager:
            return
        onnx_path, _ = QFileDialog.getOpenFileName(
            self, "Seleccionar archivo .onnx de la voz", "", "Modelo Piper (*.onnx)"
        )
        if not onnx_path:
            return
        # Buscar el json correspondiente en la misma carpeta
        json_path = onnx_path + ".json"
        import os
        if not os.path.isfile(json_path):
            json_path, _ = QFileDialog.getOpenFileName(
                self, "Seleccionar archivo .onnx.json de configuración", "", "Config Piper (*.onnx.json *.json)"
            )
            if not json_path:
                QMessageBox.warning(self, "Importar voz", "Falta el archivo .json de configuración.")
                return

        if self.tts_manager.import_voice(onnx_path, json_path):
            QMessageBox.information(self, "Importar voz", "Voz importada correctamente.")
        else:
            QMessageBox.warning(self, "Importar voz", "No se pudo importar la voz.")

    def _on_delete_voice(self):
        if not self.tts_manager:
            return
        idx = self.voice_combo.currentIndex()
        if idx < 0:
            return
        v = self.voice_combo.itemData(idx)
        if not v:
            return
        name = v["name"]
        reply = QMessageBox.question(
            self, "Eliminar voz",
            f"¿Eliminar la voz '{name}'? Se borrarán los archivos .onnx y .json.",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            if self.tts_manager.delete_voice(name):
                QMessageBox.information(self, "Eliminar voz", "Voz eliminada.")
            else:
                QMessageBox.warning(self, "Eliminar voz", "No se pudo eliminar la voz.")
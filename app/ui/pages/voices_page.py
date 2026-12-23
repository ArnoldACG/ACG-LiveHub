"""Página de VOCES - Fase 13.

Selector de voz, sliders, probar voz, importar/eliminar voz,
dispositivo de salida, volumen global.
Persiste configuración en SQLite.
"""

from PySide6.QtCore import Qt, QEvent
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QComboBox, QPushButton,
    QGroupBox, QFormLayout, QSlider, QFileDialog, QMessageBox,
    QAbstractSlider, QCheckBox
)


class VoicesPage(QWidget):
    """Página de configuración de voces TTS (global y por plataforma)."""

    def __init__(self, tts_manager=None, database=None, parent=None):
        super().__init__(parent)
        self.tts_manager = tts_manager
        self.database = database
        self._current_platform = "global"
        self._build_ui()
        self._install_wheel_blocker()
        self._load_voices()
        self._load_devices()
        self._load_from_db()

        if self.tts_manager is not None:
            self.tts_manager.voices_changed.connect(self._on_voices_changed)

    def _install_wheel_blocker(self):
        """Bloquea la rueda del mouse en sliders y combos."""
        for w in self.findChildren(QComboBox):
            w.installEventFilter(self)
        for w in self.findChildren(QAbstractSlider):
            w.installEventFilter(self)

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Wheel:
            if isinstance(obj, (QComboBox, QAbstractSlider)):
                event.ignore()
                return True
        return super().eventFilter(obj, event)

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(10)

        title = QLabel("Voces")
        title.setStyleSheet("color: #e0e0e0; font-size: 22px; font-weight: bold;")
        layout.addWidget(title)

        # --- Selector de plataforma ---
        plat_box = QGroupBox("Perfil de plataforma")
        plat_layout = QHBoxLayout(plat_box)

        plat_layout.addWidget(QLabel("Configurar voz para:"))
        self.platform_combo = QComboBox()
        self.platform_combo.addItem("Global (por defecto)", "global")
        self.platform_combo.addItem("TikTok", "tiktok")
        self.platform_combo.addItem("Twitch", "twitch")
        self.platform_combo.addItem("Kick", "kick")
        self.platform_combo.currentIndexChanged.connect(self._on_platform_changed)
        plat_layout.addWidget(self.platform_combo)

        self.platform_enabled_cb = QCheckBox("TTS activo en esta plataforma")
        self.platform_enabled_cb.setChecked(True)
        self.platform_enabled_cb.setVisible(False)
        self.platform_enabled_cb.toggled.connect(self._on_platform_flags_changed)
        plat_layout.addWidget(self.platform_enabled_cb)

        self.use_global_cb = QCheckBox("Usar configuración global")
        self.use_global_cb.setChecked(True)
        self.use_global_cb.setVisible(False)
        self.use_global_cb.toggled.connect(self._on_platform_flags_changed)
        plat_layout.addWidget(self.use_global_cb)

        plat_layout.addStretch(1)
        layout.addWidget(plat_box)

        # --- Selección de voz ---
        self.voice_box = QGroupBox("Voz")
        voice_box = self.voice_box
        voice_form = QFormLayout(voice_box)

        self.voice_combo = QComboBox()
        self.voice_combo.currentIndexChanged.connect(self._on_voice_changed)
        voice_form.addRow("Seleccionar voz:", self.voice_combo)

        self.voice_info = QLabel("")
        self.voice_info.setStyleSheet("color: #81c784; font-size: 12px;")
        voice_form.addRow("Info:", self.voice_info)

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
        voice_form.addRow("", btn_row)

        layout.addWidget(voice_box)

        # --- Parámetros de voz (sliders) ---
        self.params_box = QGroupBox("Parámetros")
        params_box = self.params_box
        params_form = QFormLayout(params_box)

        self.length_scale, self.length_scale_label = self._add_slider(
            params_form, "Velocidad (length_scale):", 50, 200, 130
        )
        self.noise_scale, self.noise_scale_label = self._add_slider(
            params_form, "Tono (noise_scale):", 0, 100, 30
        )
        self.noise_w, self.noise_w_label = self._add_slider(
            params_form, "Claridad (noise_w):", 0, 100, 40
        )
        self.volume, self.volume_label = self._add_slider(
            params_form, "Volumen:", 0, 200, 100
        )

        layout.addWidget(params_box)

        # --- Audio ---
        audio_box = QGroupBox("Audio")
        audio_form = QFormLayout(audio_box)

        self.volume_global, self.volume_global_label = self._add_slider(
            audio_form, "Volumen global:", 0, 200, 100
        )

        self.device_combo = QComboBox()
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

    def _add_slider(self, form: QFormLayout, label: str, min_val: int, max_val: int, default: int):
        """Añade un slider con label de valor. Devuelve (slider, value_label)."""
        row = QHBoxLayout()

        slider = QSlider(Qt.Horizontal)
        slider.setMinimum(min_val)
        slider.setMaximum(max_val)
        slider.setValue(default)
        slider.setMinimumWidth(200)

        value_label = QLabel(f"{default / 100.0:.2f}")
        value_label.setFixedWidth(40)
        value_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)

        def on_change(v):
            value_label.setText(f"{v / 100.0:.2f}")
            self._on_params_changed()

        slider.valueChanged.connect(on_change)

        row.addWidget(slider, 1)
        row.addWidget(value_label)
        form.addRow(label, row)

        return slider, value_label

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
            self._apply_voice_cfg_to_ui(cfg)

            self.volume_global.blockSignals(True)
            self.volume_global.setValue(int(cfg.get("global_volume", 1.0) * 100))
            self.volume_global.blockSignals(False)
            self.volume_global_label.setText(f"{cfg.get('global_volume', 1.0):.2f}")

            if cfg.get("output_device") is not None:
                idx = self.device_combo.findData(cfg["output_device"])
                if idx >= 0:
                    self.device_combo.blockSignals(True)
                    self.device_combo.setCurrentIndex(idx)
                    self.device_combo.blockSignals(False)
        except Exception as e:
            print(f"[VoicesPage] error cargando config: {e}")

    def _apply_voice_cfg_to_ui(self, cfg: dict):
        if cfg.get("voice_model"):
            saved_name = cfg["voice_model"].replace("\\", "/").split("/")[-1].replace(".onnx", "")
            for i in range(self.voice_combo.count()):
                v = self.voice_combo.itemData(i)
                if v and v.get("name") == saved_name:
                    self.voice_combo.blockSignals(True)
                    self.voice_combo.setCurrentIndex(i)
                    self.voice_combo.blockSignals(False)
                    if self._current_platform == "global":
                        self.tts_manager.set_voice_model(v["model"])
                    self._update_voice_info(v)
                    break

        for attr, key, default in (
            ("length_scale", "length_scale", 1.3),
            ("noise_scale", "noise_scale", 0.3),
            ("noise_w", "noise_w", 0.4),
            ("volume", "volume", 1.0),
        ):
            slider = getattr(self, attr)
            label = getattr(self, f"{attr}_label")
            val = cfg.get(key, default)
            if val is None:
                val = default
            slider.blockSignals(True)
            slider.setValue(int(val * 100))
            slider.blockSignals(False)
            label.setText(f"{val:.2f}")

    # --- Handlers ---

    def _on_platform_changed(self, idx: int):
        platform = self.platform_combo.itemData(idx) or "global"
        self._current_platform = platform
        is_global = (platform == "global")
        self.platform_enabled_cb.setVisible(not is_global)
        self.use_global_cb.setVisible(not is_global)

        if is_global:
            self.voice_box.setEnabled(True)
            self.params_box.setEnabled(True)
            if self.database:
                self._apply_voice_cfg_to_ui(self.database.get_tts_config())
        else:
            pcfg = self.tts_manager.get_platform_config(platform) if self.tts_manager else {}
            enabled = bool(pcfg.get("enabled", 1))
            use_global = bool(pcfg.get("use_global", 1))
            self.platform_enabled_cb.blockSignals(True)
            self.platform_enabled_cb.setChecked(enabled)
            self.platform_enabled_cb.blockSignals(False)
            self.use_global_cb.blockSignals(True)
            self.use_global_cb.setChecked(use_global)
            self.use_global_cb.blockSignals(False)
            controls_on = enabled and not use_global
            self.voice_box.setEnabled(controls_on)
            self.params_box.setEnabled(controls_on)
            if use_global and self.database:
                self._apply_voice_cfg_to_ui(self.database.get_tts_config())
            else:
                self._apply_voice_cfg_to_ui(pcfg)

    def _on_platform_flags_changed(self):
        if self._current_platform == "global" or not self.tts_manager:
            return
        enabled = self.platform_enabled_cb.isChecked()
        use_global = self.use_global_cb.isChecked()
        self.tts_manager.set_platform_config(
            self._current_platform,
            enabled=1 if enabled else 0,
            use_global=1 if use_global else 0,
        )
        controls_on = enabled and not use_global
        self.voice_box.setEnabled(controls_on)
        self.params_box.setEnabled(controls_on)
        if use_global and self.database:
            self._apply_voice_cfg_to_ui(self.database.get_tts_config())

    def _on_voices_changed(self, voices: list):
        self._load_voices()

    def _on_voice_changed(self, idx: int):
        if idx < 0 or not self.tts_manager:
            return
        v = self.voice_combo.itemData(idx)
        if v:
            self._update_voice_info(v)
            if self._current_platform == "global":
                self.tts_manager.set_voice_model(v["model"])
            else:
                self.tts_manager.set_platform_config(self._current_platform, voice_model=v["model"])

    def _update_voice_info(self, voice: dict):
        self.voice_info.setText(f"Modelo: {voice['name']} | Config: {'OK' if voice['has_config'] else 'FALTA'}")

    def _on_params_changed(self):
        if not self.tts_manager:
            return
        ls = self.length_scale.value() / 100.0
        ns = self.noise_scale.value() / 100.0
        nw = self.noise_w.value() / 100.0
        vol = self.volume.value() / 100.0
        if self._current_platform == "global":
            self.tts_manager.set_voice_param("length_scale", ls)
            self.tts_manager.set_voice_param("noise_scale", ns)
            self.tts_manager.set_voice_param("noise_w", nw)
            self.tts_manager.set_voice_param("volume", vol)
        else:
            self.tts_manager.set_platform_config(
                self._current_platform,
                length_scale=ls,
                noise_scale=ns,
                noise_w=nw,
                volume=vol,
            )
        self.tts_manager.set_global_volume(self.volume_global.value() / 100.0)

    def _on_device_changed(self, idx: int):
        if not self.tts_manager:
            return
        device_index = self.device_combo.itemData(idx)
        self.tts_manager.set_output_device(device_index)

    def _on_test_voice(self):
        if not self.tts_manager:
            return
        platform = None if self._current_platform == "global" else self._current_platform
        voice_cfg = self.tts_manager.resolve_voice_config(platform)
        text = "Hola, esta es una prueba de voz."
        if platform:
            text = f"Hola, esta es una prueba de voz para {platform}."
        import threading
        def _test():
            self.tts_manager.engine.speak(text, voice_cfg)
        threading.Thread(target=_test, daemon=True).start()

    def _on_import_voice(self):
        if not self.tts_manager:
            return
        onnx_path, _ = QFileDialog.getOpenFileName(
            self, "Seleccionar archivo .onnx de la voz", "", "Modelo Piper (*.onnx)"
        )
        if not onnx_path:
            return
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
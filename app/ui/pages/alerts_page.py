"""Página de ALERTAS - Fase 13.

Configuración de alertas por evento: follower, gift, like, share.
Solo sonido (la voz es solo para comentarios vía TTS).
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QComboBox, QPushButton,
    QGroupBox, QFormLayout, QCheckBox, QDoubleSpinBox, QSpinBox, QScrollArea
)
from PySide6.QtCore import Qt


EVENT_TYPES = [
    ("follower", "Nuevo seguidor"),
    ("gift", "Regalo recibido"),
    ("like", "Like"),
    ("share", "Compartido"),
]


class AlertsPage(QWidget):
    """Página de configuración de alertas."""

    def __init__(self, alert_manager=None, sound_manager=None, parent=None):
        super().__init__(parent)
        self.alert_manager = alert_manager
        self.sound_manager = sound_manager
        self._widgets: dict[str, dict] = {}
        self._build_ui()
        self._load_from_config()

        if self.sound_manager is not None:
            self.sound_manager.sounds_changed.connect(self._refresh_sound_combos)

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(10)

        title = QLabel("Alertas")
        title.setStyleSheet("color: #e0e0e0; font-size: 22px; font-weight: bold;")
        layout.addWidget(title)

        desc = QLabel("Configura el sonido de alerta para cada tipo de evento.")
        desc.setStyleSheet("color: #bfbfbf; font-size: 13px;")
        layout.addWidget(desc)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; background-color: transparent; }")
        scroll_widget = QWidget()
        scroll_layout = QVBoxLayout(scroll_widget)
        scroll_layout.setContentsMargins(0, 0, 0, 0)
        scroll_layout.setSpacing(10)

        for ev_type, ev_label in EVENT_TYPES:
            box = self._build_alert_box(ev_type, ev_label)
            scroll_layout.addWidget(box)

        scroll_layout.addStretch(1)
        scroll.setWidget(scroll_widget)
        layout.addWidget(scroll, 1)

    def _build_alert_box(self, ev_type: str, ev_label: str) -> QGroupBox:
        box = QGroupBox(ev_label)
        form = QFormLayout(box)

        # Habilitar
        enabled_cb = QCheckBox("Activar alerta")
        enabled_cb.stateChanged.connect(lambda state, et=ev_type: self._on_enabled_changed(et, state))
        form.addRow("", enabled_cb)

        # Sonido
        sound_combo = QComboBox()
        sound_combo.currentIndexChanged.connect(lambda idx, et=ev_type: self._on_sound_changed(et, idx))
        form.addRow("Sonido:", sound_combo)

        # Volumen
        volume = QDoubleSpinBox()
        volume.setRange(0.0, 1.0)
        volume.setSingleStep(0.05)
        volume.setValue(1.0)
        volume.setDecimals(2)
        volume.valueChanged.connect(lambda val, et=ev_type: self._on_volume_changed(et, val))
        form.addRow("Volumen:", volume)

        # Duración
        duration = QDoubleSpinBox()
        duration.setRange(0.5, 30.0)
        duration.setSingleStep(0.5)
        duration.setValue(3.0)
        duration.setDecimals(1)
        duration.setSuffix(" s")
        duration.valueChanged.connect(lambda val, et=ev_type: self._on_duration_changed(et, val))
        form.addRow("Duración:", duration)

        # Prioridad
        priority = QSpinBox()
        priority.setRange(0, 100)
        priority.setSingleStep(1)
        priority.setValue(0)
        priority.valueChanged.connect(lambda val, et=ev_type: self._on_priority_changed(et, val))
        form.addRow("Prioridad:", priority)

        # Botón probar
        test_btn = QPushButton("Probar alerta")
        test_btn.setFixedHeight(30)
        test_btn.clicked.connect(lambda *args, et=ev_type: self._on_test_alert(et))
        form.addRow("", test_btn)

        self._widgets[ev_type] = {
            "box": box,
            "enabled": enabled_cb,
            "sound_combo": sound_combo,
            "volume": volume,
            "duration": duration,
            "priority": priority,
            "test_btn": test_btn,
        }
        return box

    def _refresh_sound_combos(self, sounds: list = None):
        if sounds is None:
            sounds = self.sound_manager.list_sounds() if self.sound_manager else []
        for ev_type, w in self._widgets.items():
            combo = w["sound_combo"]
            current = combo.currentData()
            combo.blockSignals(True)
            combo.clear()
            combo.addItem("(Ninguno)", None)
            for s in sounds:
                combo.addItem(s["name"], s["file"])
            idx = combo.findData(current)
            if idx >= 0:
                combo.setCurrentIndex(idx)
            combo.blockSignals(False)

    def _load_from_config(self):
        if self.sound_manager:
            self._refresh_sound_combos()

        if not self.alert_manager:
            return
        for ev_type, w in self._widgets.items():
            cfg = self.alert_manager.get_config(ev_type)

            w["enabled"].blockSignals(True)
            w["enabled"].setChecked(bool(cfg.get("enabled", 0)))
            w["enabled"].blockSignals(False)

            sound_file = cfg.get("sound_file")
            if sound_file:
                idx = w["sound_combo"].findData(sound_file)
                if idx >= 0:
                    w["sound_combo"].blockSignals(True)
                    w["sound_combo"].setCurrentIndex(idx)
                    w["sound_combo"].blockSignals(False)

            w["volume"].blockSignals(True)
            w["volume"].setValue(cfg.get("volume", 1.0))
            w["volume"].blockSignals(False)

            w["duration"].blockSignals(True)
            w["duration"].setValue(cfg.get("duration", 3.0))
            w["duration"].blockSignals(False)

            w["priority"].blockSignals(True)
            w["priority"].setValue(cfg.get("priority", 0))
            w["priority"].blockSignals(False)

    # --- Handlers ---

    def _on_enabled_changed(self, ev_type: str, state: int):
        if self.alert_manager:
            self.alert_manager.set_config(ev_type, enabled=1 if state else 0)

    def _on_sound_changed(self, ev_type: str, idx: int):
        if not self.alert_manager:
            return
        sound_file = self._widgets[ev_type]["sound_combo"].itemData(idx)
        self.alert_manager.set_config(ev_type, sound_file=sound_file)

    def _on_volume_changed(self, ev_type: str, value: float):
        if self.alert_manager:
            self.alert_manager.set_config(ev_type, volume=value)

    def _on_duration_changed(self, ev_type: str, value: float):
        if self.alert_manager:
            self.alert_manager.set_config(ev_type, duration=value)

    def _on_priority_changed(self, ev_type: str, value: int):
        if self.alert_manager:
            self.alert_manager.set_config(ev_type, priority=value)

    def _on_test_alert(self, ev_type: str):
        if not self.alert_manager:
            return
        test_event = {
            "type": ev_type,
            "username": "test_user",
            "message": "mensaje de prueba",
            "gift_name": "Rosa",
            "gift_count": 1,
            "likes_count": 10,
        }
        self.alert_manager.on_event(test_event)
"""Página de ALERTAS - Fase 13.

Configuración de alertas por evento: follower, gift, like, share.
Solo sonido (la voz es solo para comentarios vía TTS).
Sliders para volumen, duración y prioridad.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QComboBox, QPushButton,
    QGroupBox, QFormLayout, QCheckBox, QSlider, QScrollArea
)
from PySide6.QtCore import Qt, QEvent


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
        self._install_wheel_blocker()
        self._load_from_config()

        if self.sound_manager is not None:
            self.sound_manager.sounds_changed.connect(self._refresh_sound_combos)

    def _install_wheel_blocker(self):
        from PySide6.QtWidgets import QComboBox, QAbstractSlider
        for w in self.findChildren(QComboBox):
            w.installEventFilter(self)
        for w in self.findChildren(QAbstractSlider):
            w.installEventFilter(self)

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Wheel:
            from PySide6.QtWidgets import QComboBox, QAbstractSlider, QScrollArea
            if isinstance(obj, (QComboBox, QAbstractSlider)):
                p = obj.parent()
                while p is not None:
                    if isinstance(p, QScrollArea):
                        bar = p.verticalScrollBar()
                        delta = event.angleDelta().y()
                        # Mover la barra: 120 unidades de ángulo = 1 paso de rueda
                        bar.setValue(bar.value() - delta // 2)
                        return True
                    p = p.parent()
                return True
        return super().eventFilter(obj, event)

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

    def _add_slider(self, form: QFormLayout, label: str, min_val: int, max_val: int,
                    default: int, suffix: str = "", scale: float = 100.0, on_change=None):
        """Añade un slider con label de valor. Devuelve (slider, value_label)."""
        row = QHBoxLayout()

        slider = QSlider(Qt.Horizontal)
        slider.setMinimum(min_val)
        slider.setMaximum(max_val)
        slider.setValue(default)
        slider.setMinimumWidth(200)

        value_label = QLabel(f"{default / scale:.2f}{suffix}")
        value_label.setFixedWidth(60)
        value_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)

        def on_value_changed(v):
            value_label.setText(f"{v / scale:.2f}{suffix}")
            if on_change:
                on_change(v)

        slider.valueChanged.connect(on_value_changed)

        row.addWidget(slider, 1)
        row.addWidget(value_label)
        form.addRow(label, row)

        return slider, value_label

    def _build_alert_box(self, ev_type: str, ev_label: str) -> QGroupBox:
        box = QGroupBox(ev_label)
        form = QFormLayout(box)

        enabled_cb = QCheckBox("Activar alerta")
        enabled_cb.stateChanged.connect(lambda state, et=ev_type: self._on_enabled_changed(et, state))
        form.addRow("", enabled_cb)

        sound_combo = QComboBox()
        sound_combo.currentIndexChanged.connect(lambda idx, et=ev_type: self._on_sound_changed(et, idx))
        form.addRow("Sonido:", sound_combo)

        volume, volume_label = self._add_slider(
            form, "Volumen:", 0, 100, 100, "", 100.0,
            on_change=lambda v, et=ev_type: self._on_volume_changed(et, v / 100.0)
        )

        duration, duration_label = self._add_slider(
            form, "Duración:", 5, 300, 30, " s", 10.0,
            on_change=lambda v, et=ev_type: self._on_duration_changed(et, v / 10.0)
        )

        priority, priority_label = self._add_slider(
            form, "Prioridad:", 0, 100, 0, "", 1.0,
            on_change=lambda v, et=ev_type: self._on_priority_changed(et, v)
        )

        test_btn = QPushButton("Probar alerta")
        test_btn.setFixedHeight(30)
        test_btn.clicked.connect(lambda *args, et=ev_type: self._on_test_alert(et))
        form.addRow("", test_btn)

        self._widgets[ev_type] = {
            "box": box,
            "enabled": enabled_cb,
            "sound_combo": sound_combo,
            "volume": volume,
            "volume_label": volume_label,
            "duration": duration,
            "duration_label": duration_label,
            "priority": priority,
            "priority_label": priority_label,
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
            w["volume"].setValue(int(cfg.get("volume", 1.0) * 100))
            w["volume"].blockSignals(False)
            w["volume_label"].setText(f"{cfg.get('volume', 1.0):.2f}")

            w["duration"].blockSignals(True)
            w["duration"].setValue(int(cfg.get("duration", 3.0) * 10))
            w["duration"].blockSignals(False)
            w["duration_label"].setText(f"{cfg.get('duration', 3.0):.2f} s")

            w["priority"].blockSignals(True)
            w["priority"].setValue(int(cfg.get("priority", 0)))
            w["priority"].blockSignals(False)
            w["priority_label"].setText(f"{cfg.get('priority', 0):.0f}")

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
"""Página del Cronómetro Extensible (Subathon Timer).

Cada plataforma (TikTok, Twitch, Kick) tiene su propia sección con
reglas independientes de cuántos segundos suma por evento.
"""

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QGroupBox, QFormLayout, QSpinBox, QCheckBox, QScrollArea
)

from app.core.timer_manager import TimerManager, format_seconds


class TimerPage(QWidget):
    """Interfaz para controlar el cronómetro extensible y sus reglas por plataforma."""

    def __init__(self, timer_manager: TimerManager, overlay_server=None, parent=None):
        super().__init__(parent)
        self.timer_manager = timer_manager
        self.overlay_server = overlay_server
        self._plat_widgets: dict[str, dict] = {}
        self._build_ui()
        self._load_config()
        self.timer_manager.time_updated.connect(self._on_time_updated)
        self._on_time_updated(self.timer_manager.get_state())

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 18, 24, 18)
        layout.setSpacing(10)

        title = QLabel("Cronómetro Extensible")
        title.setStyleSheet("color: #e0e0e0; font-size: 22px; font-weight: bold;")
        layout.addWidget(title)

        # Display principal
        self.time_label = QLabel("01:00:00")
        self.time_label.setAlignment(Qt.AlignCenter)
        self.time_label.setStyleSheet(
            "color: #ffffff; font-size: 48px; font-weight: bold; "
            "background-color: #1e1e1e; border: 2px solid #3e3e42; "
            "border-radius: 10px; padding: 12px;"
        )
        layout.addWidget(self.time_label)

        self.last_event_label = QLabel("Estado: Pausado")
        self.last_event_label.setAlignment(Qt.AlignCenter)
        self.last_event_label.setStyleSheet("color: #81c784; font-size: 13px;")
        layout.addWidget(self.last_event_label)

        # Controles
        ctrl = QHBoxLayout()
        for text, cb in [
            ("Iniciar", self.timer_manager.start),
            ("Pausar", self.timer_manager.pause),
            ("Resetear", lambda: self.timer_manager.reset(self.initial_spin.value() * 60)),
            ("+1 min", lambda: self.timer_manager.add_seconds(60, "Manual +1m")),
            ("+5 min", lambda: self.timer_manager.add_seconds(300, "Manual +5m")),
            ("-1 min", lambda: self.timer_manager.add_seconds(-60, "Manual -1m")),
        ]:
            btn = QPushButton(text)
            btn.setFixedHeight(34)
            btn.clicked.connect(cb)
            ctrl.addWidget(btn)
        layout.addLayout(ctrl)

        # Overlay URL
        ov_row = QHBoxLayout()
        base = self.overlay_server.base_url if self.overlay_server else "http://127.0.0.1:8080"
        self.overlay_url = f"{base}/overlay/timer"
        ov_label = QLabel(f"Overlay OBS: {self.overlay_url}")
        ov_label.setStyleSheet("color: #bfbfbf; font-size: 12px;")
        ov_row.addWidget(ov_label, 1)

        copy_btn = QPushButton("Copiar URL")
        copy_btn.setFixedHeight(30)
        copy_btn.clicked.connect(lambda: QGuiApplication.clipboard().setText(self.overlay_url))
        ov_row.addWidget(copy_btn)
        layout.addLayout(ov_row)

        # Área desplazable con configuración general + las 3 plataformas hacia abajo
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; background-color: transparent; }")
        scroll_widget = QWidget()
        scroll_layout = QVBoxLayout(scroll_widget)
        scroll_layout.setContentsMargins(0, 4, 4, 4)
        scroll_layout.setSpacing(10)

        # General
        gen_box = QGroupBox("General")
        gen_form = QFormLayout(gen_box)
        self.enabled_cb = QCheckBox("Sumar tiempo automáticamente con eventos")
        self.enabled_cb.toggled.connect(self._save_rules)
        gen_form.addRow("", self.enabled_cb)

        self.initial_spin = self._make_spin(1, 1440, 60, " min")
        self.max_spin = self._make_spin(1, 72, 12, " h")
        gen_form.addRow("Tiempo inicial (al resetear):", self.initial_spin)
        gen_form.addRow("Tope máximo:", self.max_spin)
        scroll_layout.addWidget(gen_box)

        # Secciones por plataforma (una debajo de otra)
        scroll_layout.addWidget(
            self._build_platform_box(
                "tiktok",
                "TikTok LIVE",
                "#ff2c55",
                [
                    ("seconds_per_gift", "Por regalo (x cantidad):", 15),
                    ("seconds_per_follow", "Por nuevo seguidor:", 0),
                ],
            )
        )
        scroll_layout.addWidget(
            self._build_platform_box(
                "twitch",
                "Twitch",
                "#9146ff",
                [
                    ("seconds_per_sub", "Por suscripción:", 60),
                    ("seconds_per_100_bits", "Por cada 100 bits:", 30),
                    ("seconds_per_follow", "Por nuevo seguidor:", 0),
                ],
            )
        )
        scroll_layout.addWidget(
            self._build_platform_box(
                "kick",
                "Kick",
                "#53fc18",
                [
                    ("seconds_per_sub", "Por suscripción:", 180),
                    ("seconds_per_gift", "Por regalo / sub regalada:", 180),
                    ("seconds_per_follow", "Por nuevo seguidor:", 0),
                ],
            )
        )

        scroll_layout.addStretch(1)
        scroll.setWidget(scroll_widget)
        layout.addWidget(scroll, 1)

    def _build_platform_box(
        self, platform: str, title: str, color: str, fields: list[tuple[str, str, int]]
    ) -> QGroupBox:
        box = QGroupBox(title)
        box.setStyleSheet(
            f"QGroupBox {{ font-weight: bold; color: {color}; border: 1px solid #3e3e42; "
            f"border-radius: 6px; margin-top: 8px; padding: 10px 12px 8px 12px; }}"
            f"QGroupBox::title {{ subcontrol-origin: margin; left: 10px; padding: 0 4px; }}"
        )
        form = QFormLayout(box)

        enabled_cb = QCheckBox(f"Sumar tiempo con {title}")
        enabled_cb.toggled.connect(self._save_rules)
        form.addRow("", enabled_cb)

        spins: dict[str, QSpinBox] = {}
        for key, label, default in fields:
            spin = self._make_spin(0, 3600, default, " seg")
            form.addRow(label, spin)
            spins[key] = spin

        self._plat_widgets[platform] = {"enabled": enabled_cb, "spins": spins}
        return box

    def _make_spin(self, min_v: int, max_v: int, default: int, suffix: str) -> QSpinBox:
        s = QSpinBox()
        s.setRange(min_v, max_v)
        s.setValue(default)
        s.setSuffix(suffix)
        s.valueChanged.connect(self._save_rules)
        return s

    def _all_widgets(self) -> list:
        ws = [self.enabled_cb, self.initial_spin, self.max_spin]
        for pw in self._plat_widgets.values():
            ws.append(pw["enabled"])
            ws.extend(pw["spins"].values())
        return ws

    def _load_config(self):
        cfg = self.timer_manager.get_config()
        ws = self._all_widgets()
        for w in ws:
            w.blockSignals(True)

        self.enabled_cb.setChecked(bool(cfg.get("enabled", True)))
        self.initial_spin.setValue(max(1, int(cfg.get("initial_seconds", 3600) // 60)))
        self.max_spin.setValue(max(1, int(cfg.get("max_seconds", 43200) // 3600)))

        plat_rules = cfg.get("platform_rules", {})
        for p, pw in self._plat_widgets.items():
            rules = plat_rules.get(p, {})
            pw["enabled"].setChecked(bool(rules.get("enabled", True)))
            for key, spin in pw["spins"].items():
                if key in rules:
                    spin.setValue(int(rules[key]))

        for w in ws:
            w.blockSignals(False)

    def _save_rules(self):
        plat_rules: dict[str, dict] = {}
        for p, pw in self._plat_widgets.items():
            entry = {"enabled": pw["enabled"].isChecked()}
            for key, spin in pw["spins"].items():
                entry[key] = spin.value()
            plat_rules[p] = entry

        self.timer_manager.update_config(
            enabled=self.enabled_cb.isChecked(),
            initial_seconds=self.initial_spin.value() * 60,
            max_seconds=self.max_spin.value() * 3600,
            platform_rules=plat_rules,
        )

    def _on_time_updated(self, state: dict):
        self.time_label.setText(state.get("formatted", format_seconds(state.get("remaining", 0))))
        running = state.get("running", False)
        status = "Corriendo" if running else "Pausado"
        last_add = state.get("last_add", 0)
        reason = state.get("last_reason", "")
        if last_add:
            sign = "+" if last_add > 0 else ""
            self.last_event_label.setText(f"{status} · {sign}{last_add}s ({reason})")
        else:
            self.last_event_label.setText(f"Estado: {status}")

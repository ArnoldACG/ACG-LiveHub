"""Página de CHAT - Fase 13.

Muestra comentarios en tiempo real y controles del TTS.
Sliders para configuración de cola y filtros.
Incluye filtro de lectura por rol (botones exclusivos: Todos / Solo subs / Solo subs+mods).
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTextEdit,
    QLineEdit, QSlider, QGroupBox, QFormLayout, QCheckBox, QScrollArea,
    QButtonGroup
)
from PySide6.QtCore import Qt, QEvent
import logging

logger = logging.getLogger(__name__)


class ChatPage(QWidget):
    """Página de CHAT con lista de comentarios y controles TTS."""

    def __init__(self, tts_manager=None, database=None, parent=None):
        super().__init__(parent)
        self.tts_manager = tts_manager
        self.database = database
        self._comments: list[dict] = []
        self._max_comments = 200
        self.role_buttons: dict[str, QPushButton] = {}

        self._build_ui()
        self._install_wheel_blocker()
        self._load_from_db()

        if self.tts_manager is not None:
            self.tts_manager.queue_size_changed.connect(self._on_queue_size)
            self.tts_manager.speaking_started.connect(self._on_speaking_started)
            self.tts_manager.speaking_finished.connect(self._on_speaking_finished)
            self.tts_manager.tts_state_changed.connect(self._on_tts_state_changed)
            self.tts_manager.stats_changed.connect(self._on_stats_changed)

    def _install_wheel_blocker(self):
        from PySide6.QtWidgets import QComboBox, QAbstractSlider
        for w in self.findChildren(QComboBox):
            w.installEventFilter(self)
        for w in self.findChildren(QAbstractSlider):
            w.installEventFilter(self)

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Wheel:
            from PySide6.QtWidgets import QComboBox, QAbstractSlider
            if isinstance(obj, (QComboBox, QAbstractSlider)):
                event.ignore()
                return True
        return super().eventFilter(obj, event)

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(10)

        title = QLabel("Chat")
        title.setStyleSheet("color: #e0e0e0; font-size: 22px; font-weight: bold;")
        layout.addWidget(title)

        controls = QHBoxLayout()

        self.tts_toggle_btn = QPushButton("TTS: Activado")
        self.tts_toggle_btn.setFixedHeight(34)
        self.tts_toggle_btn.setCheckable(True)
        self.tts_toggle_btn.setChecked(True)
        self.tts_toggle_btn.clicked.connect(self._on_tts_toggle)
        controls.addWidget(self.tts_toggle_btn)

        self.pause_btn = QPushButton("Pausar")
        self.pause_btn.setFixedHeight(34)
        self.pause_btn.clicked.connect(self._on_pause)
        controls.addWidget(self.pause_btn)

        self.resume_btn = QPushButton("Reanudar")
        self.resume_btn.setFixedHeight(34)
        self.resume_btn.clicked.connect(self._on_resume)
        controls.addWidget(self.resume_btn)

        self.repeat_btn = QPushButton("Repetir último")
        self.repeat_btn.setFixedHeight(34)
        self.repeat_btn.clicked.connect(self._on_repeat)
        controls.addWidget(self.repeat_btn)

        self.clear_btn = QPushButton("Vaciar cola")
        self.clear_btn.setFixedHeight(34)
        self.clear_btn.clicked.connect(self._on_clear)
        controls.addWidget(self.clear_btn)

        controls.addStretch(1)
        layout.addLayout(controls)

        self.queue_label = QLabel("Cola TTS: 0")
        self.queue_label.setStyleSheet("color: #bfbfbf; font-size: 13px;")
        layout.addWidget(self.queue_label)

        self.comments_view = QTextEdit()
        self.comments_view.setReadOnly(True)
        self.comments_view.setStyleSheet(
            "background-color: #1e1e1e; color: #e0e0e0; "
            "border: 1px solid #3e3e42; border-radius: 4px; "
            "font-size: 13px; padding: 8px;"
        )
        layout.addWidget(self.comments_view, 1)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; background-color: transparent; }")
        scroll_widget = QWidget()
        scroll_layout = QVBoxLayout(scroll_widget)
        scroll_layout.setContentsMargins(0, 0, 0, 0)
        scroll_layout.setSpacing(10)

        filters_box = QGroupBox("Filtros")
        form = QFormLayout(filters_box)

        # --- Filtro de lectura por rol (botones exclusivos) ---
        role_group = QButtonGroup(self)
        role_group.setExclusive(True)
        role_row = QHBoxLayout()
        for label, value in [("Todos", "all"), ("Solo subs", "subs"), ("Solo subs + mods", "subs_mods")]:
            btn = QPushButton(label)
            btn.setCheckable(True)
            btn.setFixedHeight(30)
            btn.clicked.connect(lambda checked=False, v=value: self._on_role_button(v))
            role_group.addButton(btn)
            role_row.addWidget(btn)
            self.role_buttons[value] = btn
        role_row.addStretch(1)
        form.addRow("Leer solo:", role_row)

        self.max_length_input = self._add_slider(
            form, "Longitud máxima:", 10, 500, 200, "", 1.0,
            on_change=lambda v: self._on_max_length_changed(v)
        )

        self.ignored_input = QLineEdit()
        self.ignored_input.setPlaceholderText("usuarios separados por coma")
        self.ignored_input.editingFinished.connect(self._on_ignored_changed)
        form.addRow("Ignorar usuarios:", self.ignored_input)

        self.filtered_input = QLineEdit()
        self.filtered_input.setPlaceholderText("palabras separadas por coma")
        self.filtered_input.editingFinished.connect(self._on_filtered_changed)
        form.addRow("Filtrar palabras:", self.filtered_input)

        self.priority_input = QLineEdit()
        self.priority_input.setPlaceholderText("usuarios VIP separados por coma")
        self.priority_input.editingFinished.connect(self._on_priority_changed)
        form.addRow("Priorizar usuarios:", self.priority_input)

        scroll_layout.addWidget(filters_box)

        queue_box = QGroupBox("Cola")
        queue_form = QFormLayout(queue_box)

        self.max_size_input = self._add_slider(
            queue_form, "Tamaño máximo de cola:", 1, 100, 10, "", 1.0,
            on_change=lambda v: self._on_max_size_changed(v)
        )

        self.expire_input = self._add_slider(
            queue_form, "Expiración (segundos):", 1, 120, 15, " s", 1.0,
            on_change=lambda v: self._on_expire_changed(v)
        )

        self.min_interval_input = self._add_slider(
            queue_form, "Tiempo entre mensajes:", 0, 500, 50, " s", 100.0,
            on_change=lambda v: self._on_min_interval_changed(v / 100.0)
        )

        self.whitelist_checkbox = QCheckBox("Solo leer usuarios seleccionados")
        self.whitelist_checkbox.stateChanged.connect(self._on_whitelist_toggled)
        queue_form.addRow("", self.whitelist_checkbox)

        self.whitelist_input = QLineEdit()
        self.whitelist_input.setPlaceholderText("usuarios whitelist separados por coma")
        self.whitelist_input.editingFinished.connect(self._on_whitelist_changed)
        queue_form.addRow("Usuarios whitelist:", self.whitelist_input)

        scroll_layout.addWidget(queue_box)
        scroll_layout.addStretch(1)
        scroll.setWidget(scroll_widget)
        layout.addWidget(scroll)

    def _add_slider(self, form: QFormLayout, label: str, min_val: int, max_val: int,
                    default: int, suffix: str = "", scale: float = 1.0, on_change=None):
        row = QHBoxLayout()

        slider = QSlider(Qt.Horizontal)
        slider.setMinimum(min_val)
        slider.setMaximum(max_val)
        slider.setValue(default)
        slider.setMinimumWidth(200)

        value_label = QLabel(f"{default / scale:.2f}{suffix}" if scale != 1.0 else f"{default}{suffix}")
        value_label.setFixedWidth(60)
        value_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)

        def on_value_changed(v):
            if scale != 1.0:
                value_label.setText(f"{v / scale:.2f}{suffix}")
            else:
                value_label.setText(f"{v}{suffix}")
            if on_change:
                on_change(v)

        slider.valueChanged.connect(on_value_changed)

        row.addWidget(slider, 1)
        row.addWidget(value_label)
        form.addRow(label, row)

        return slider, value_label

    def _load_from_db(self):
        if not self.database or not self.tts_manager:
            return
        try:
            cfg = self.database.get_tts_config()
            self.max_length_input[0].setValue(cfg.get("max_length", 200))
            self.max_length_input[1].setText(str(cfg.get("max_length", 200)))

            self.max_size_input[0].setValue(cfg.get("queue_max_size", 10))
            self.max_size_input[1].setText(str(cfg.get("queue_max_size", 10)))

            self.expire_input[0].setValue(int(cfg.get("expire_seconds", 15.0)))
            self.expire_input[1].setText(f"{cfg.get('expire_seconds', 15.0):.0f} s")

            self.min_interval_input[0].setValue(int(cfg.get("min_interval", 0.5) * 100))
            self.min_interval_input[1].setText(f"{cfg.get('min_interval', 0.5):.2f} s")

            self.tts_toggle_btn.setChecked(bool(cfg.get("enabled", 0)))

            ignored = self.database.get_filters("ignored_users")
            filtered = self.database.get_filters("filtered_words")
            priority = self.database.get_filters("priority_users")
            self.ignored_input.setText(", ".join(ignored))
            self.filtered_input.setText(", ".join(filtered))
            self.priority_input.setText(", ".join(priority))

            mode = self.database.get_setting("chat_filter", "all")
            if mode in self.role_buttons:
                self.role_buttons[mode].setChecked(True)
        except Exception as e:
            print(f"[ChatPage] error cargando config: {e}")

    def on_event(self, event: dict):
        platform = (event.get("platform") or "").upper()
        prefix = f"[{platform}] " if platform else ""
        ev_type = event.get("type", "")
        username = event.get("username", "") or ""
        message = event.get("message", "") or ""

        if ev_type == "comment":
            line = f"{prefix}[CHAT] {username}: {message}"
        elif ev_type == "gift":
            line = f"{prefix}[GIFT] {username} envió {event.get('gift_name', '')} x{event.get('gift_count', 1)}"
        elif ev_type == "like":
            line = f"{prefix}[LIKE] {username} dio {event.get('likes_count', 1)} likes"
        elif ev_type == "follower":
            line = f"{prefix}[FOLLOW] {username} te siguió"
        elif ev_type == "share":
            line = f"{prefix}[SHARE] {username} compartió"
        elif ev_type == "subscription":
            line = f"{prefix}[SUB] {username} se suscribió ({event.get('gift_count', 1)}m)"
        elif ev_type == "raid":
            line = f"{prefix}[RAID] {username} trajo {event.get('gift_count', 0)} viewers"
        elif ev_type == "cheer":
            line = f"{prefix}[BITS] {username} envió {event.get('gift_count', 0)} bits: {message}"
        else:
            line = f"{prefix}[{ev_type.upper()}] {username}"

        self._comments.append({"line": line, "event": event})
        if len(self._comments) > self._max_comments:
            self._comments = self._comments[-self._max_comments:]

        self.comments_view.append(line)

        if self.tts_manager is not None:
            self.tts_manager.on_event(event)

    def _on_tts_toggle(self, checked: bool):
        if self.tts_manager:
            self.tts_manager.set_enabled(checked)
        self.tts_toggle_btn.setText("TTS: Activado" if checked else "TTS: Desactivado")

    def _on_pause(self):
        if self.tts_manager:
            self.tts_manager.pause()
            self.queue_label.setText("Cola TTS: PAUSADA")

    def _on_resume(self):
        if self.tts_manager:
            self.tts_manager.resume()

    def _on_repeat(self):
        if self.tts_manager:
            self.tts_manager.repeat_last()

    def _on_clear(self):
        if self.tts_manager:
            self.tts_manager.clear_queue()
        self.queue_label.setText("Cola TTS: 0")

    def _on_max_length_changed(self, value: int):
        if self.tts_manager:
            self.tts_manager.set_max_length(value)

    def _on_ignored_changed(self):
        if self.tts_manager:
            users = [u.strip() for u in self.ignored_input.text().split(",") if u.strip()]
            self.tts_manager.set_ignored_users(users)

    def _on_filtered_changed(self):
        if self.tts_manager:
            words = [w.strip() for w in self.filtered_input.text().split(",") if w.strip()]
            self.tts_manager.set_filtered_words(words)

    def _on_priority_changed(self):
        if self.tts_manager:
            users = [u.strip() for u in self.priority_input.text().split(",") if u.strip()]
            self.tts_manager.set_priority_users(users)

    def _on_role_button(self, value: str):
        if self.tts_manager:
            self.tts_manager.set_chat_filter(value)
        if self.database:
            self.database.set_setting("chat_filter", value)

    def _on_max_size_changed(self, value: int):
        if self.tts_manager:
            self.tts_manager.set_queue_max_size(value)

    def _on_expire_changed(self, value: float):
        if self.tts_manager:
            self.tts_manager.set_expire_seconds(value)

    def _on_min_interval_changed(self, value: float):
        if self.tts_manager:
            self.tts_manager.set_min_interval(value)

    def _on_whitelist_toggled(self, state: int):
        if self.tts_manager:
            self.tts_manager.set_whitelist_enabled(bool(state))

    def _on_whitelist_changed(self):
        if self.tts_manager:
            users = [u.strip() for u in self.whitelist_input.text().split(",") if u.strip()]
            self.tts_manager.set_whitelist_users(users)

    def _on_queue_size(self, size: int):
        if not self.tts_manager or not self.tts_manager.queue.is_paused():
            self.queue_label.setText(f"Cola TTS: {size}")

    def _on_speaking_started(self, event: dict):
        username = event.get("username", "")
        self.comments_view.append(f"    → Leyendo: {username}")

    def _on_speaking_finished(self, event: dict):
        pass

    def _on_tts_state_changed(self, enabled: bool):
        self.tts_toggle_btn.setChecked(enabled)
        self.tts_toggle_btn.setText("TTS: Activado" if enabled else "TTS: Desactivado")

    def _on_stats_changed(self, stats: dict):
        pass
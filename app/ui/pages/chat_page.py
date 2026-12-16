"""Página de CHAT - Fase 5.

Muestra comentarios en tiempo real y controles del TTS.
Persiste filtros y configuración de cola en SQLite.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTextEdit,
    QLineEdit, QSpinBox, QDoubleSpinBox, QGroupBox, QFormLayout, QCheckBox
)
from PySide6.QtCore import Qt


class ChatPage(QWidget):
    """Página de CHAT con lista de comentarios y controles TTS."""

    def __init__(self, tts_manager=None, database=None, parent=None):
        super().__init__(parent)
        self.tts_manager = tts_manager
        self.database = database
        self._comments: list[dict] = []
        self._max_comments = 200

        self._build_ui()
        self._load_from_db()

        if self.tts_manager is not None:
            self.tts_manager.queue_size_changed.connect(self._on_queue_size)
            self.tts_manager.speaking_started.connect(self._on_speaking_started)
            self.tts_manager.speaking_finished.connect(self._on_speaking_finished)
            self.tts_manager.tts_state_changed.connect(self._on_tts_state_changed)
            self.tts_manager.stats_changed.connect(self._on_stats_changed)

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

        # --- Filtros ---
        filters_box = QGroupBox("Filtros")
        filters_box.setStyleSheet(
            "QGroupBox { color: #bfbfbf; border: 1px solid #3e3e42; "
            "border-radius: 4px; margin-top: 10px; padding-top: 10px; } "
            "QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 5px; }"
        )
        form = QFormLayout(filters_box)

        self.max_length_input = QSpinBox()
        self.max_length_input.setRange(10, 500)
        self.max_length_input.setValue(200)
        self.max_length_input.setStyleSheet("background-color: #2d2d30; color: #e0e0e0; padding: 4px;")
        self.max_length_input.valueChanged.connect(self._on_max_length_changed)
        form.addRow("Longitud máxima:", self.max_length_input)

        self.ignored_input = QLineEdit()
        self.ignored_input.setPlaceholderText("usuarios separados por coma")
        self.ignored_input.setStyleSheet("background-color: #2d2d30; color: #e0e0e0; padding: 4px;")
        self.ignored_input.editingFinished.connect(self._on_ignored_changed)
        form.addRow("Ignorar usuarios:", self.ignored_input)

        self.filtered_input = QLineEdit()
        self.filtered_input.setPlaceholderText("palabras separadas por coma")
        self.filtered_input.setStyleSheet("background-color: #2d2d30; color: #e0e0e0; padding: 4px;")
        self.filtered_input.editingFinished.connect(self._on_filtered_changed)
        form.addRow("Filtrar palabras:", self.filtered_input)

        self.priority_input = QLineEdit()
        self.priority_input.setPlaceholderText("usuarios VIP separados por coma")
        self.priority_input.setStyleSheet("background-color: #2d2d30; color: #e0e0e0; padding: 4px;")
        self.priority_input.editingFinished.connect(self._on_priority_changed)
        form.addRow("Priorizar usuarios:", self.priority_input)

        layout.addWidget(filters_box)

        # --- Cola ---
        queue_box = QGroupBox("Cola")
        queue_box.setStyleSheet(
            "QGroupBox { color: #bfbfbf; border: 1px solid #3e3e42; "
            "border-radius: 4px; margin-top: 10px; padding-top: 10px; } "
            "QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 5px; }"
        )
        queue_form = QFormLayout(queue_box)

        self.max_size_input = QSpinBox()
        self.max_size_input.setRange(1, 100)
        self.max_size_input.setValue(10)
        self.max_size_input.setStyleSheet("background-color: #2d2d30; color: #e0e0e0; padding: 4px;")
        self.max_size_input.valueChanged.connect(self._on_max_size_changed)
        queue_form.addRow("Tamaño máximo de cola:", self.max_size_input)

        self.expire_input = QDoubleSpinBox()
        self.expire_input.setRange(1.0, 120.0)
        self.expire_input.setSingleStep(1.0)
        self.expire_input.setValue(15.0)
        self.expire_input.setDecimals(1)
        self.expire_input.setStyleSheet("background-color: #2d2d30; color: #e0e0e0; padding: 4px;")
        self.expire_input.valueChanged.connect(self._on_expire_changed)
        queue_form.addRow("Expiración (segundos):", self.expire_input)

        self.min_interval_input = QDoubleSpinBox()
        self.min_interval_input.setRange(0.0, 5.0)
        self.min_interval_input.setSingleStep(0.1)
        self.min_interval_input.setValue(0.5)
        self.min_interval_input.setDecimals(2)
        self.min_interval_input.setStyleSheet("background-color: #2d2d30; color: #e0e0e0; padding: 4px;")
        self.min_interval_input.valueChanged.connect(self._on_min_interval_changed)
        queue_form.addRow("Tiempo entre mensajes:", self.min_interval_input)

        self.whitelist_checkbox = QCheckBox("Solo leer usuarios seleccionados")
        self.whitelist_checkbox.setStyleSheet("color: #bfbfbf;")
        self.whitelist_checkbox.stateChanged.connect(self._on_whitelist_toggled)
        queue_form.addRow("", self.whitelist_checkbox)

        self.whitelist_input = QLineEdit()
        self.whitelist_input.setPlaceholderText("usuarios whitelist separados por coma")
        self.whitelist_input.setStyleSheet("background-color: #2d2d30; color: #e0e0e0; padding: 4px;")
        self.whitelist_input.editingFinished.connect(self._on_whitelist_changed)
        queue_form.addRow("Usuarios whitelist:", self.whitelist_input)

        layout.addWidget(queue_box)

    def _load_from_db(self):
        if not self.database or not self.tts_manager:
            return
        try:
            cfg = self.database.get_tts_config()
            self.max_length_input.setValue(cfg.get("max_length", 200))
            self.max_size_input.setValue(cfg.get("queue_max_size", 10))
            self.expire_input.setValue(cfg.get("expire_seconds", 15.0))
            self.min_interval_input.setValue(cfg.get("min_interval", 0.5))
            self.tts_toggle_btn.setChecked(bool(cfg.get("enabled", 1)))

            ignored = self.database.get_filters("ignored_users")
            filtered = self.database.get_filters("filtered_words")
            priority = self.database.get_filters("priority_users")
            self.ignored_input.setText(", ".join(ignored))
            self.filtered_input.setText(", ".join(filtered))
            self.priority_input.setText(", ".join(priority))
        except Exception as e:
            print(f"[ChatPage] error cargando config: {e}")

    def on_event(self, event: dict):
        ev_type = event.get("type", "")
        username = event.get("username", "") or ""
        message = event.get("message", "") or ""

        if ev_type == "comment":
            line = f"[CHAT] {username}: {message}"
        elif ev_type == "gift":
            line = f"[GIFT] {username} envió {event.get('gift_name', '')} x{event.get('gift_count', 1)}"
        elif ev_type == "like":
            line = f"[LIKE] {username} dio {event.get('likes_count', 1)} likes"
        elif ev_type == "follower":
            line = f"[FOLLOW] {username} te siguió"
        elif ev_type == "share":
            line = f"[SHARE] {username} compartió"
        else:
            line = f"[{ev_type.upper()}] {username}"

        self._comments.append({"line": line, "event": event})
        if len(self._comments) > self._max_comments:
            self._comments = self._comments[-self._max_comments:]

        self.comments_view.append(line)

        if self.tts_manager is not None:
            self.tts_manager.on_event(event)

    # --- Handlers de UI ---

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

    # --- Handlers de señales del tts_manager ---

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
        # Podría mostrarse en algún label, por ahora solo log
        pass
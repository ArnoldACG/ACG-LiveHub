"""Página de ESTADÍSTICAS - Fase 11.

Contadores en vivo + lista de eventos recientes + sesiones anteriores.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QListWidget, QListWidgetItem,
    QPushButton, QGroupBox, QGridLayout, QMessageBox, QTextEdit
)
from PySide6.QtCore import Qt


class StatisticsPage(QWidget):
    """Página de estadísticas."""

    def __init__(self, stats_manager=None, parent=None):
        super().__init__(parent)
        self.stats_manager = stats_manager
        self._build_ui()
        self._load_sessions()

        if self.stats_manager is not None:
            self.stats_manager.stats_changed.connect(self._on_stats_changed)
            self.stats_manager.events_changed.connect(self._on_events_changed)

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(10)

        title = QLabel("Estadísticas")
        title.setStyleSheet("color: #e0e0e0; font-size: 22px; font-weight: bold;")
        layout.addWidget(title)

        desc = QLabel("Contadores en vivo de la sesión actual + historial de sesiones.")
        desc.setStyleSheet("color: #bfbfbf; font-size: 13px;")
        layout.addWidget(desc)

        # --- Contadores en vivo ---
        counters_box = QGroupBox("Contadores de la sesión actual")
        counters_box.setStyleSheet(
            "QGroupBox { color: #bfbfbf; border: 1px solid #3e3e42; "
            "border-radius: 4px; margin-top: 10px; padding-top: 10px; } "
            "QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 5px; }"
        )
        grid = QGridLayout(counters_box)

        self.counter_labels = {}
        labels = [
            ("comments", "Comentarios"),
            ("likes", "Likes"),
            ("gifts", "Regalos"),
            ("followers", "Seguidores"),
            ("shares", "Compartidos"),
            ("total", "Total eventos"),
        ]
        for i, (key, label) in enumerate(labels):
            l = QLabel(label)
            l.setStyleSheet("color: #bfbfbf; font-size: 13px;")
            grid.addWidget(l, i // 3, (i % 3) * 2)
            v = QLabel("0")
            v.setStyleSheet("color: #81c784; font-size: 20px; font-weight: bold;")
            grid.addWidget(v, i // 3, (i % 3) * 2 + 1)
            self.counter_labels[key] = v

        layout.addWidget(counters_box)

        # --- Últimos eventos ---
        events_box = QGroupBox("Últimos eventos (500)")
        events_box.setStyleSheet(
            "QGroupBox { color: #bfbfbf; border: 1px solid #3e3e42; "
            "border-radius: 4px; margin-top: 10px; padding-top: 10px; } "
            "QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 5px; }"
        )
        events_layout = QVBoxLayout(events_box)

        self.events_view = QTextEdit()
        self.events_view.setReadOnly(True)
        self.events_view.setStyleSheet(
            "background-color: #1e1e1e; color: #e0e0e0; "
            "border: 1px solid #3e3e42; border-radius: 4px; "
            "font-size: 12px; padding: 8px;"
        )
        self.events_view.setMinimumHeight(200)
        events_layout.addWidget(self.events_view)

        layout.addWidget(events_box)

        # --- Sesiones anteriores ---
        sessions_box = QGroupBox("Sesiones anteriores")
        sessions_box.setStyleSheet(
            "QGroupBox { color: #bfbfbf; border: 1px solid #3e3e42; "
            "border-radius: 4px; margin-top: 10px; padding-top: 10px; } "
            "QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 5px; }"
        )
        sessions_layout = QVBoxLayout(sessions_box)

        self.sessions_list = QListWidget()
        self.sessions_list.setStyleSheet(
            "background-color: #1e1e1e; color: #e0e0e0; "
            "border: 1px solid #3e3e42; border-radius: 4px; "
            "font-size: 12px; padding: 4px;"
        )
        self.sessions_list.setMaximumHeight(150)
        sessions_layout.addWidget(self.sessions_list)

        clear_row = QHBoxLayout()
        self.clear_btn = QPushButton("Limpiar historial de sesiones")
        self.clear_btn.setFixedHeight(32)
        self.clear_btn.clicked.connect(self._on_clear_history)
        clear_row.addWidget(self.clear_btn)
        clear_row.addStretch(1)
        sessions_layout.addLayout(clear_row)

        layout.addWidget(sessions_box)

    def _load_sessions(self):
        if not self.stats_manager:
            return
        self.sessions_list.clear()
        sessions = self.stats_manager.get_sessions()
        for s in sessions:
            start = s.get("started_at", "") or ""
            end = s.get("ended_at", "") or "en curso"
            streamer = s.get("streamer_username", "?") or "?"
            text = (
                f"[{start[:19]}] → {end[:19] if end != 'en curso' else end} | "
                f"{streamer} | "
                f"C:{s.get('comments', 0)} L:{s.get('likes', 0)} "
                f"G:{s.get('gifts', 0)} F:{s.get('followers', 0)} S:{s.get('shares', 0)}"
            )
            self.sessions_list.addItem(text)

    def _on_stats_changed(self, counters: dict):
        for key, label in self.counter_labels.items():
            label.setText(str(counters.get(key, 0)))

    def _on_events_changed(self, events: list):
        lines = []
        for ev in events[-50:]:  # últimos 50 en la vista
            t = ev.get("type", "?")
            u = ev.get("username", "")
            m = ev.get("message", "") or ""
            g = ev.get("gift_name", "") or ""
            lines.append(f"[{t.upper()}] {u}: {m or g}")
        self.events_view.setPlainText("\n".join(lines))

    def _on_clear_history(self):
        if not self.stats_manager:
            return
        reply = QMessageBox.question(
            self, "Limpiar historial",
            "¿Borrar todas las sesiones anteriores? (Los contadores en vivo no se tocan.)",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            self.stats_manager.clear_history()
            self._load_sessions()
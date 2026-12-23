"""Barra lateral izquierda con 10 botones de módulo - Fase 2."""

from PySide6.QtWidgets import QWidget, QVBoxLayout, QPushButton
from PySide6.QtCore import Signal


class Sidebar(QWidget):
    """Barra lateral con botones de navegación modular."""

    module_selected = Signal(int)

    def __init__(self):
        super().__init__()
        self.setFixedWidth(220)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 20, 10, 20)
        layout.setSpacing(8)

        module_buttons = [
            ("INICIO", "Vista general"),
            ("CONEXIÓN", "TikTok, Twitch y Kick"),
            ("CHAT", "Comentarios"),
            ("VOCES", "Motor TTS"),
            ("ALERTAS", "Alertas y sonidos"),
            ("SONIDOS", "Efectos de sonido"),
            ("AUTOMATIZACIONES", "Reglas y comandos"),
            ("OVERLAYS", "Notificaciones visuales"),
            ("ESTADÍSTICAS", "Panel de datos"),
            ("CONFIGURACIÓN", "Preferencias"),
            ("CRONÓMETRO", "Cronómetro extensible (Subathon)"),
        ]

        self.buttons = []
        for idx, (text, tooltip) in enumerate(module_buttons):
            btn = QPushButton(text)
            btn.setCheckable(True)
            btn.setFixedHeight(40)
            btn.setToolTip(tooltip)
            btn.clicked.connect(lambda *args, i=idx: self._on_selected(i))
            layout.addWidget(btn)
            self.buttons.append(btn)

        layout.addStretch(1)

        if self.buttons:
            self.buttons[0].setChecked(True)

    def _on_selected(self, idx):
        """Emite señal de módulo seleccionado y marca el botón activo."""
        for i, btn in enumerate(self.buttons):
            btn.setChecked(i == idx)
        self.module_selected.emit(idx)
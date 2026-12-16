"""Placeholder para panel central - Fase 2.

Esta página se muestra mientras no se seleccione un módulo específico.
Se reemplazará por la página correspondiente en fases posteriores.
"""

from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel
from PySide6.QtCore import Qt


class PlaceholderPage(QWidget):
    """Widget placeholder que muestra un mensaje hasta que se selecciona un módulo."""

    def __init__(self, text: str = "Selecciona un módulo"):
        super().__init__()
        layout = QVBoxLayout(self)
        self.label = QLabel(text)
        self.label.setAlignment(Qt.AlignCenter)
        self.label.setStyleSheet("color: #81c784; font-size: 18px;")
        layout.addWidget(self.label, 1)

    def set_text(self, text: str):
        """Actualiza el texto mostrado en el placeholder."""
        self.label.setText(text)
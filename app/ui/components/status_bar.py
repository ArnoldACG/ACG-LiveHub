"""Panel inferior - actividad reciente y cola TTS - Fase 2.

Contiene:
- Sección de actividad reciente
- Visualización de cola TTS
- Indicador de estado de reproducción
"""

from PySide6.QtWidgets import QWidget, QHBoxLayout, QVBoxLayout, QLabel
from PySide6.QtCore import Qt


class StatusBar(QWidget):
    """Panel inferior con actividad y controles de TTS."""

    def __init__(self):
        super().__init__()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(15, 10, 15, 10)
        layout.setSpacing(30)

        # Panel izquierdo: Actividad reciente
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setSpacing(5)

        left_title = QLabel("ACTIVIDAD RECIENTE")
        left_title.setStyleSheet("color: #81c784; font-size: 11px; font-weight: bold; margin-bottom: 5px;")
        left_layout.addWidget(left_title)

        self.recent_activity = QLabel("Ninguna actividad reciente")
        self.recent_activity.setStyleSheet("color: #bfbfbf; font-size: 11px;")
        left_layout.addWidget(self.recent_activity)

        left_layout.addStretch(1)

        # Panel central: Cola TTS
        center_widget = QWidget()
        center_layout = QVBoxLayout(center_widget)
        center_layout.setSpacing(5)

        center_title = QLabel("COLA TTS")
        center_title.setStyleSheet("color: #81c784; font-size: 11px; font-weight: bold; margin-bottom: 5px;")
        center_layout.addWidget(center_title)

        self.tts_queue = QLabel("Cola vacía")
        self.tts_queue.setStyleSheet("color: #bfbfbf; font-size: 11px;")
        center_layout.addWidget(self.tts_queue)

        center_layout.addStretch(1)

        # Panel derecho: Reproducción
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setSpacing(5)

        right_title = QLabel("REPRODUCCIÓN")
        right_title.setStyleSheet("color: #81c784; font-size: 11px; font-weight: bold; margin-bottom: 5px;")
        right_layout.addWidget(right_title)

        self.playback_status = QLabel("Detenido")
        self.playback_status.setStyleSheet("color: #bfbfbf; font-size: 11px;")
        right_layout.addWidget(self.playback_status)

        right_layout.addStretch(1)

        # Agregar al layout horizontal principal
        layout.addWidget(left_widget, 1)
        layout.addWidget(center_widget, 2)
        layout.addWidget(right_widget, 1)
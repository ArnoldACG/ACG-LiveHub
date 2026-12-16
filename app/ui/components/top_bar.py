"""Panel superior - estado conexión y usuario - Fase 2."""

from PySide6.QtWidgets import QWidget, QHBoxLayout, QLabel, QPushButton
from PySide6.QtCore import Qt


class TopBar(QWidget):
    """Panel superior con estado de conexión, usuario y controles."""

    def __init__(self):
        super().__init__()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(15, 8, 15, 8)
        layout.setSpacing(10)

        # Indicador de estado
        self.status_indicator = QLabel()
        self.status_indicator.setFixedSize(12, 12)
        self.status_indicator.setStyleSheet(
            "background-color: #e57373; border-radius: 6px;"
        )
        layout.addWidget(self.status_indicator)

        # Texto de estado
        self.status_label = QLabel("Desconectado")
        self.status_label.setStyleSheet("color: #bfbfbf; font-size: 13px;")
        layout.addWidget(self.status_label)

        layout.addStretch(1)

        # Botones de control
        self.btn_min = QPushButton("–")
        self.btn_min.setFixedSize(28, 28)
        self.btn_min.setStyleSheet(
            "QPushButton { background-color: #3e3e42; color: #e0e0e0; "
            "border: 1px solid #555558; border-radius: 4px; padding: 0; font-size: 16px; } "
            "QPushButton:hover { background-color: #ae81ff; }"
        )
        self.btn_min.clicked.connect(self._on_minimize)
        layout.addWidget(self.btn_min)

        self.btn_close = QPushButton("×")
        self.btn_close.setFixedSize(28, 28)
        self.btn_close.setStyleSheet(
            "QPushButton { background-color: #3e3e42; color: #e0e0e0; "
            "border: 1px solid #555558; border-radius: 4px; padding: 0; font-size: 16px; } "
            "QPushButton:hover { background-color: #f44336; }"
        )
        self.btn_close.clicked.connect(self._on_close)
        layout.addWidget(self.btn_close)

        # Usuario conectado
        self.user_label = QLabel("Ningún usuario conectado")
        self.user_label.setStyleSheet("color: #81c784; font-size: 13px;")
        layout.addWidget(self.user_label)

    def _on_minimize(self):
        """Minimiza la ventana."""
        window = self.window()
        if window:
            window.showMinimized()

    def _on_close(self):
        """Cierra la ventana."""
        window = self.window()
        if window:
            window.close()
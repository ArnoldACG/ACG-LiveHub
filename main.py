"""ACG Live Studio - Aplicación de escritorio para notificaciones e interacción de TikTok LIVE.

Módulo Fase 1: Preparación del entorno y estructura.
Este archivo abre una ventana vacía de PySide6 y cierra limpiamente.
"""

import sys
from PySide6.QtWidgets import QApplication, QMainWindow


class MainWindow(QMainWindow):
    """Ventana principal vacía de ACG Live Studio."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("ACG Live Studio")
        self.resize(1200, 800)
        # Ventana vacía - la interfaz completa se añadirá en fases posteriores


def main():
    """Punto de entrada de la aplicación."""
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
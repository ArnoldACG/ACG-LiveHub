"""ACG LiveHub - Punto de entrada.

Usa qasync para integrar asyncio con Qt.
Configura logging global antes de arrancar.
"""

import sys
import asyncio
import logging
import os

from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QIcon
from qasync import QEventLoop

from app.utils.logger import setup_logging
from app.utils.paths import get_resource_path


def main():
    setup_logging()
    logger = logging.getLogger(__name__)
    logger.info("ACG LiveHub arrancando...")

    from app.ui.main_window import MainWindow

    app = QApplication(sys.argv)

    # Icono de la app (con get_resource_path para que funcione empaquetado)
    icon_path = get_resource_path(os.path.join("assets", "icons", "acg_livehub.ico"))
    if os.path.isfile(icon_path):
        app.setWindowIcon(QIcon(icon_path))

    loop = QEventLoop(app)
    asyncio.set_event_loop(loop)

    window = MainWindow()
    window.show()
    logger.info("MainWindow mostrada")

    with loop:
        loop.run_forever()

    logger.info("ACG LiveHub cerrada")


if __name__ == "__main__":
    main()
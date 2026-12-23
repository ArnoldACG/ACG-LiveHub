"""ACG LiveHub - Punto de entrada.

Usa qasync para integrar asyncio con Qt.
Configura logging global antes de arrancar.
"""

import sys
import asyncio
import logging
import os
import threading

from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QIcon
from qasync import QEventLoop

from app.utils.logger import setup_logging
from app.utils.paths import get_resource_path
from app.utils.version import VERSION, check_for_update


def main():
    setup_logging()
    logger = logging.getLogger(__name__)
    logger.info("ACG LiveHub v%s arrancando...", VERSION)

    from app.ui.main_window import MainWindow

    app = QApplication(sys.argv)

    icon_path = get_resource_path(os.path.join("assets", "icons", "acg_livehub.ico"))
    if os.path.isfile(icon_path):
        app.setWindowIcon(QIcon(icon_path))

    loop = QEventLoop(app)
    asyncio.set_event_loop(loop)

    window = MainWindow()
    window.show()
    logger.info("MainWindow mostrada")

    # Comprobar actualizaciones en segundo plano
    def _check_update():
        result = check_for_update()
        if result.get("status") == "update":
            from PySide6.QtWidgets import QMessageBox
            from PySide6.QtCore import QTimer, QUrl
            from PySide6.QtGui import QDesktopServices

            def show_msg():
                msg = QMessageBox(window)
                msg.setWindowTitle("Actualización disponible")
                msg.setText(
                    f"Hay una nueva versión disponible: v{result['version']}\n\n"
                    f"¿Quieres abrir la página de descarga?"
                )
                btn_open = msg.addButton("Abrir Releases", QMessageBox.AcceptRole)
                msg.addButton("Ahora no", QMessageBox.RejectRole)
                msg.exec()
                if msg.clickedButton() == btn_open:
                    QDesktopServices.openUrl(QUrl(result["url"]))

            QTimer.singleShot(0, show_msg)

    threading.Thread(target=_check_update, daemon=True).start()

    with loop:
        loop.run_forever()

    logger.info("ACG LiveHub cerrada")


if __name__ == "__main__":
    main()
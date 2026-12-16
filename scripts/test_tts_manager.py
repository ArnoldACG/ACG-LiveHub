"""Script de prueba para TtsManager standalone."""

import os
import sys

# Forzar DLLs de PySide6 (evita conflicto con otro Qt en PATH)
try:
    import PySide6
    pyside_dir = os.path.dirname(PySide6.__file__)
    os.environ["PATH"] = pyside_dir + os.pathsep + os.environ.get("PATH", "")
    os.environ["QT_PLUGIN_PATH"] = os.path.join(pyside_dir, "plugins")
except ImportError:
    pass

sys.path.insert(0, ".")

import asyncio
from qasync import QEventLoop
from PySide6.QtWidgets import QApplication

from app.tts.tts_manager import TtsManager


async def run_test():
    mgr = TtsManager()

    def on_size(n):
        print(f"[QUEUE_SIZE] {n}")

    def on_speaking_started(ev):
        print(f"[SPEAKING] {ev.get('username', '')}: {ev.get('message', '')}")

    def on_speaking_finished(ev):
        print(f"[DONE] {ev.get('username', '')}")

    mgr.queue_size_changed.connect(on_size)
    mgr.speaking_started.connect(on_speaking_started)
    mgr.speaking_finished.connect(on_speaking_finished)

    print("Simulando eventos...")
    for i in range(3):
        mgr.on_event({
            "type": "comment",
            "username": f"user{i}",
            "message": f"mensaje de prueba {i}",
            "timestamp": None,
        })
        await asyncio.sleep(0.1)

    print("Esperando a que se reproduzcan...")
    await asyncio.sleep(10)

    mgr.shutdown()
    print("Test terminado")


def main():
    app = QApplication(sys.argv[:1])
    loop = QEventLoop(app)
    asyncio.set_event_loop(loop)

    with loop:
        loop.run_until_complete(run_test())


if __name__ == "__main__":
    main()
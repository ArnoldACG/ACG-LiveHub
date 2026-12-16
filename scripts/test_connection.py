"""Script de prueba para verificar conexión TikTokLive sin UI.

Uso: python scripts/test_connection.py <username>
Ejemplo: python scripts/test_connection.py @algun_usuario
"""

import sys
import asyncio

from qasync import QEventLoop
from PySide6.QtWidgets import QApplication

from app.providers.tiktok.tiktok_provider import TikTokProvider


async def run_test(username: str):
    provider = TikTokProvider()

    def on_state(state: str):
        print(f"[STATE] {state}")

    def on_event(event: dict):
        print(f"[EVENT] {event['type']}: {event.get('username', '')} -> {event.get('message') or event.get('gift_name') or event.get('likes_count') or ''}")

    provider.connection_state_changed.connect(on_state)
    provider.event_received.connect(on_event)

    print(f"Conectando a {username}...")
    ok = await provider.connect(username)
    if not ok:
        print("No se pudo iniciar la conexión")
        return

    # Esperar 30 segundos para recibir eventos
    try:
        await asyncio.sleep(30)
    except asyncio.CancelledError:
        pass

    print("Desconectando...")
    await provider.disconnect()


def main():
    if len(sys.argv) < 2:
        print("Uso: python scripts/test_connection.py <username>")
        print("Ejemplo: python scripts/test_connection.py @algun_usuario")
        sys.exit(1)

    username = sys.argv[1]

    app = QApplication(sys.argv[:1])
    loop = QEventLoop(app)
    asyncio.set_event_loop(loop)

    with loop:
        loop.run_until_complete(run_test(username))


if __name__ == "__main__":
    main()
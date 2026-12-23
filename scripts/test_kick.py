"""Script standalone para probar kicksdk-py."""
import asyncio
import kicksdk.aio


async def main():
    chatroom_id = int(input("Chatroom ID: ").strip())
    channel_id_str = input("Channel ID (opcional, Enter para omitir): ").strip()
    channel_id = int(channel_id_str) if channel_id_str else None

    print(f"Conectando a chatroom {chatroom_id}, channel {channel_id}...")
    async with kicksdk.aio.connect_chat(chatroom_id, channel_id) as chat:
        print("Conectado. Esperando eventos (Ctrl+C para salir)...")
        async for e in chat:
            print("EVENTO:", e)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Saliendo...")
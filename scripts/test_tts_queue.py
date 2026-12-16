"""Script de prueba para TtsQueue."""

import time
import sys
sys.path.insert(0, ".")

from app.tts.tts_queue import TtsQueue, QueueItem


def main():
    q = TtsQueue(max_size=3, expire_seconds=5, burst_threshold=2)

    print("Añadiendo 5 items (max_size=3)...")
    for i in range(5):
        q.enqueue(QueueItem(text=f"mensaje {i}", username=f"user{i}", priority=0))
        print(f"  añadido {i}, tamaño: {q.size()}")

    print("\nSacando todos:")
    while not q.is_empty():
        item = q.dequeue()
        if item:
            print(f"  sacado: {item.text} (prio={item.priority}, user={item.username})")

    print("\nPrueba de prioridades:")
    q.enqueue(QueueItem(text="normal 1", priority=0))
    q.enqueue(QueueItem(text="VIP 1", priority=10))
    q.enqueue(QueueItem(text="normal 2", priority=0))
    q.enqueue(QueueItem(text="VIP 2", priority=10))

    while not q.is_empty():
        item = q.dequeue()
        print(f"  sacado: {item.text} (prio={item.priority})")

    print("\nPrueba de expiración:")
    q.enqueue(QueueItem(text="expirado"))
    time.sleep(6)
    print(f"  tamaño tras expirar: {q.size()} (debe ser 0)")
    print(f"  dequeue tras expirar: {q.dequeue()}")


if __name__ == "__main__":
    main()
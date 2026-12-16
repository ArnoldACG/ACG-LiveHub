"""Script de prueba para PiperEngine standalone."""

import sys
sys.path.insert(0, ".")

from app.tts.piper_engine import PiperEngine


def main():
    engine = PiperEngine()

    print("Voces disponibles:")
    for v in engine.list_voices():
        print(" -", v["name"], "| config:", v["has_config"])

    print("\nSintetizando y reproduciendo...")
    ok = engine.speak("Hola, esto es una prueba del motor de voz.")
    print("Resultado:", "OK" if ok else "FALLÓ")


if __name__ == "__main__":
    main()
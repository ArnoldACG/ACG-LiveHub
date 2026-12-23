"""Genera un sonido 'bip' genérico (CC0 por generación) para las alertas.

Crea assets/sounds/bip.wav (200ms, 880Hz, sine wave con fade out).
"""

import os
import wave
import numpy as np


def generate_bip(output_path="assets/sounds/bip.wav", duration=0.2, freq=880, sample_rate=22050):
    n_samples = int(duration * sample_rate)
    t = np.linspace(0, duration, n_samples, endpoint=False)
    # Sine wave
    wave_data = np.sin(2 * np.pi * freq * t)
    # Envelope: fade in 10ms, fade out 50ms
    fade_in = int(0.01 * sample_rate)
    fade_out = int(0.05 * sample_rate)
    envelope = np.ones(n_samples)
    envelope[:fade_in] = np.linspace(0, 1, fade_in)
    envelope[-fade_out:] = np.linspace(1, 0, fade_out)
    wave_data = wave_data * envelope
    # Convert to int16
    pcm = (wave_data * 32767 * 0.5).astype(np.int16)
    # Write WAV
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with wave.open(output_path, "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm.tobytes())
    print(f"Generado: {output_path}")


if __name__ == "__main__":
    generate_bip()
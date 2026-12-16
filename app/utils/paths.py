"""Utilidades de rutas para recursos, compatible con PyInstaller."""

import os
import sys


def get_resource_path(relative_path: str) -> str:
    """Devuelve la ruta absoluta a un recurso.

    - Si la app está empaquetada (PyInstaller), busca en sys._MEIPASS.
    - Si se ejecuta con python main.py, busca en el directorio actual.
    """
    if hasattr(sys, "_MEIPASS"):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)
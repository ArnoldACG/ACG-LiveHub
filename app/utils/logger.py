"""Configuración de logging para ACG LIVEHUB.

Logs a archivo (logs/acg_live_studio.log) y a consola.
Rotación automática (5 archivos de 5MB cada uno).
"""

import logging
import os
from logging.handlers import RotatingFileHandler


def setup_logging(log_dir: str = "logs", level: int = logging.INFO):
    """Configura el logging global.

    - Archivo: logs/acg_live_studio.log (rotación 5MB x 5 archivos)
    - Consola: solo INFO y superiores
    """
    os.makedirs(log_dir, exist_ok=True)
    log_path = os.path.join(log_dir, "acg_live_studio.log")

    # Formato
    fmt = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    datefmt = "%Y-%m-%d %H:%M:%S"

    # Logger raíz
    root = logging.getLogger()
    root.setLevel(level)

    # Quitar handlers existentes (por si se llama dos veces)
    for h in list(root.handlers):
        root.removeHandler(h)

    # Handler a archivo con rotación
    file_handler = RotatingFileHandler(
        log_path,
        maxBytes=5 * 1024 * 1024,  # 5 MB
        backupCount=5,
        encoding="utf-8",
    )
    file_handler.setLevel(level)
    file_handler.setFormatter(logging.Formatter(fmt, datefmt))
    root.addHandler(file_handler)

    # Handler a consola
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.WARNING)  # solo WARNING+ en consola
    console_handler.setFormatter(logging.Formatter(fmt, datefmt))
    root.addHandler(console_handler)

    return root


def get_logger(name: str) -> logging.Logger:
    """Devuelve un logger con el nombre dado."""
    return logging.getLogger(name)
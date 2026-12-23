"""Base provider module for ACG Live Studio."""

import abc
from abc import abstractmethod
from PySide6.QtCore import QObject, Signal


class _QABCMeta(type(QObject), abc.ABCMeta):
    """Metaclass que combina Shiboken (QObject) con ABCMeta.

    Shiboken debe ir primero en la herencia para evitar el error
    'Shiboken.ObjectType.__new__ is not safe'.
    Además, se reimplementa la lógica de ABC para que @abstractmethod
    funcione (PySide6 la rompe por defecto).
    """
    def __new__(mcls, name, bases, namespace, **kwargs):
        cls = super().__new__(mcls, name, bases, namespace, **kwargs)
        abc._abc_init(cls)
        return cls

    def __call__(cls, *args, **kwargs):
        if getattr(cls, "__abstractmethods__", None):
            raise TypeError(
                f"Can't instantiate abstract class {cls.__name__} "
                f"with abstract methods {cls.__abstractmethods__}"
            )
        return super().__call__(*args, **kwargs)


class BaseProvider(QObject, metaclass=_QABCMeta):
    """Clase base para proveedores."""

    platform: str = ""

    connection_state_changed = Signal(str)
    event_received = Signal(dict)

    def __init__(self):
        super().__init__()
        self._connected: bool = False
        self._username: str = ""

    @property
    def is_connected(self) -> bool:
        return self._connected

    @abstractmethod
    async def start(self, username: str = "") -> bool:
        raise NotImplementedError

    @abstractmethod
    async def stop(self) -> None:
        raise NotImplementedError

    def reset_state(self) -> None:
        self._connected = False
        self._username = ""
        self.connection_state_changed.emit("desconectado")
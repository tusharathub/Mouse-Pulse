"""Abstract interfaces (protocols) decoupling tracking engines from Win32 backends."""

from __future__ import annotations

from queue import SimpleQueue
from typing import Protocol

from mousepulse.core.models import RawMouseEvent


class MouseInputBackend(Protocol):
    """Protocol implemented by system-wide mouse input capture backends."""

    def start(self, event_queue: SimpleQueue[RawMouseEvent]) -> None:
        """Start capturing mouse events and pushing them into ``event_queue``."""

    def stop(self) -> None:
        """Stop capturing mouse events and release OS resources."""

    def is_healthy(self) -> bool:
        """Return True if the capture backend is running normally."""

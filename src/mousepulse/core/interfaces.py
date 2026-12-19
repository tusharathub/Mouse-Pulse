"""Abstract interfaces (protocols) decoupling tracking engines from Win32 backends."""

from __future__ import annotations

from queue import SimpleQueue
from typing import Protocol

from mousepulse.core.models import AppIdentity, MonitorInfo, RawMouseEvent


class MouseInputBackend(Protocol):
    """Protocol implemented by system-wide mouse input capture backends."""

    def start(self, event_queue: SimpleQueue[RawMouseEvent]) -> None:
        """Start capturing mouse events and pushing them into ``event_queue``."""

    def stop(self) -> None:
        """Stop capturing mouse events and release OS resources."""

    def is_healthy(self) -> bool:
        """Return True if the capture backend is running normally."""


class MonitorProvider(Protocol):
    """Protocol implemented by OS-specific display topology providers."""

    def get_monitors(self) -> list[MonitorInfo]:
        """Enumerate currently connected monitors in virtual-desktop pixel space."""


class SystemEventMonitor(Protocol):
    """Protocol for listening to OS display, power, and session state notifications."""

    def start(self) -> None:
        """Begin listening for OS broadcast/session notifications."""

    def stop(self) -> None:
        """Stop listening and release OS window/handle resources."""

    def is_running(self) -> bool:
        """Return True when the event listener is active."""


class ForegroundAppProvider(Protocol):
    """Protocol for privacy-safe foreground application identity providers."""

    def get_foreground_app(self) -> AppIdentity:
        """Return the currently active foreground application without reading window content."""

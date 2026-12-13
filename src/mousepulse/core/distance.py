"""Euclidean cursor distance calculator in virtual-desktop pixel space."""

from __future__ import annotations

import math


class DistanceCalculator:
    """Computes consecutive Euclidean pixel distances without retaining coordinate history.

    Supports negative virtual-desktop coordinates across multi-monitor layouts and
    resets its anchor on state discontinuities (start, resume, display change, sleep/wake)
    to avoid counting artificial jumps.
    """

    def __init__(self) -> None:
        self._previous_position: tuple[int, int] | None = None

    @property
    def has_anchor(self) -> bool:
        """Return True when a valid previous cursor coordinate is anchored."""
        return self._previous_position is not None

    def reset_anchor(self) -> None:
        """Clear the previous position so the next event establishes a fresh baseline."""
        self._previous_position = None

    def process_position(self, x: int, y: int) -> float:
        """Return Euclidean distance in pixels from the previous cursor position.

        On the first coordinate after initialization or an anchor reset, sets the
        baseline position and returns ``0.0``.
        """
        if self._previous_position is None:
            self._previous_position = (x, y)
            return 0.0

        prev_x, prev_y = self._previous_position
        self._previous_position = (x, y)
        if x == prev_x and y == prev_y:
            return 0.0
        return math.hypot(x - prev_x, y - prev_y)

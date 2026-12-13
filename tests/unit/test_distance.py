"""Unit tests for Euclidean virtual-desktop cursor distance calculations."""

from __future__ import annotations

import math

import pytest

from mousepulse.core.distance import DistanceCalculator


def test_first_coordinate_establishes_anchor_with_zero_distance() -> None:
    calc = DistanceCalculator()
    assert calc.has_anchor is False

    d = calc.process_position(500, 300)
    assert d == 0.0
    assert calc.has_anchor is True


def test_euclidean_distance_and_repeated_point() -> None:
    calc = DistanceCalculator()
    assert calc.process_position(0, 0) == 0.0
    assert calc.process_position(3, 4) == pytest.approx(5.0)
    assert calc.process_position(3, 4) == 0.0
    assert calc.process_position(3, 14) == pytest.approx(10.0)


def test_negative_virtual_desktop_coordinates() -> None:
    calc = DistanceCalculator()
    assert calc.process_position(-1920, -100) == 0.0
    d = calc.process_position(0, 200)
    assert d == pytest.approx(math.hypot(1920, 300))


def test_reset_anchor_prevents_artificial_jump() -> None:
    calc = DistanceCalculator()
    assert calc.process_position(100, 100) == 0.0
    assert calc.process_position(110, 100) == pytest.approx(10.0)

    calc.reset_anchor()
    assert calc.has_anchor is False

    # Jumping across screens after pause/resume/display change must yield 0.0.
    assert calc.process_position(3000, 1500) == 0.0
    assert calc.process_position(3006, 1508) == pytest.approx(10.0)

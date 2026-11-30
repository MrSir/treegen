import math

import pytest

from treegen.services.geometry import vector_math
from treegen.services.geometry.vector_math import Vector3


def test_add() -> None:
    assert (5.0, 7.0, 9.0) == vector_math.add((1.0, 2.0, 3.0), (4.0, 5.0, 6.0))


def test_subtract() -> None:
    assert (-3.0, -3.0, -3.0) == vector_math.subtract((1.0, 2.0, 3.0), (4.0, 5.0, 6.0))


def test_scale() -> None:
    assert (2.0, -4.0, 6.0) == vector_math.scale((1.0, -2.0, 3.0), 2.0)


def test_dot() -> None:
    assert 32.0 == vector_math.dot((1.0, 2.0, 3.0), (4.0, 5.0, 6.0))


@pytest.mark.parametrize(
    ("a", "b", "expected"),
    [
        ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)),
        ((0.0, 1.0, 0.0), (1.0, 0.0, 0.0), (0.0, 0.0, -1.0)),
        ((1.0, 2.0, 3.0), (4.0, 5.0, 6.0), (-3.0, 6.0, -3.0)),
    ],
)
def test_cross(a: Vector3, b: Vector3, expected: Vector3) -> None:
    assert expected == vector_math.cross(a, b)


def test_length() -> None:
    assert 13.0 == vector_math.length((3.0, 4.0, 12.0))


def test_distance() -> None:
    assert 5.0 == vector_math.distance((1.0, 1.0, 1.0), (4.0, 5.0, 1.0))


@pytest.mark.parametrize(
    ("vector", "expected"),
    [
        ((0.0, 3.0, 4.0), (0.0, 0.6, 0.8)),
        ((0.0, 0.0, 0.0), (0.0, 0.0, 1.0)),
        ((1e-10, 0.0, 0.0), (0.0, 0.0, 1.0)),
    ],
)
def test_normalize(vector: Vector3, expected: Vector3) -> None:
    assert pytest.approx(expected) == vector_math.normalize(vector)


@pytest.mark.parametrize(
    ("t", "expected"),
    [
        (0.0, (1.0, 2.0, 3.0)),
        (0.5, (2.0, 3.0, 4.0)),
        (1.0, (3.0, 4.0, 5.0)),
    ],
)
def test_lerp(t: float, expected: Vector3) -> None:
    assert pytest.approx(expected) == vector_math.lerp((1.0, 2.0, 3.0), (3.0, 4.0, 5.0), t)


@pytest.mark.parametrize(
    ("vector", "expected"),
    [
        ((0.0, 0.0, 1.0), (0.0, 1.0, 0.0)),
        ((1.0, 0.0, 0.0), (0.0, 0.0, 1.0)),
        ((0.0, 2.0, 0.0), (0.0, 0.0, -1.0)),
    ],
)
def test_perpendicular(vector: Vector3, expected: Vector3) -> None:
    assert pytest.approx(expected) == vector_math.perpendicular(vector)


@pytest.mark.parametrize(
    ("vector", "axis", "angle", "expected"),
    [
        ((1.0, 0.0, 0.0), (0.0, 0.0, 1.0), math.pi / 2.0, (0.0, 1.0, 0.0)),
        ((1.0, 0.0, 0.0), (0.0, 0.0, 5.0), math.pi, (-1.0, 0.0, 0.0)),
        ((0.0, 0.0, 1.0), (0.0, 1.0, 0.0), math.pi / 2.0, (1.0, 0.0, 0.0)),
        ((0.0, 0.0, 1.0), (0.0, 0.0, 1.0), 1.0, (0.0, 0.0, 1.0)),
        ((1.0, 2.0, 3.0), (1.0, 0.0, 0.0), 0.0, (1.0, 2.0, 3.0)),
    ],
)
def test_rotate(vector: Vector3, axis: Vector3, angle: float, expected: Vector3) -> None:
    assert pytest.approx(expected, abs=1e-12) == vector_math.rotate(vector, axis, angle)


def test_remove_component() -> None:
    assert (1.0, 2.0, 0.0) == vector_math.remove_component((1.0, 2.0, 3.0), (0.0, 0.0, 1.0))

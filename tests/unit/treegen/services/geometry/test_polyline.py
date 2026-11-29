import pytest

from treegen.services.geometry.polyline import Polyline, PolylineSample
from treegen.services.geometry.vector_math import Vector3


@pytest.mark.parametrize(
    ("points", "expected"),
    [
        (((0.0, 0.0, 0.0),), (0.0,)),
        (((0.0, 0.0, 0.0), (0.0, 0.0, 2.0), (3.0, 0.0, 6.0)), (0.0, 2.0, 7.0)),
        (((1.0, 1.0, 1.0), (1.0, 1.0, 1.0)), (0.0, 0.0)),
    ],
)
def test_cumulative_distances(points: tuple[Vector3, ...], expected: tuple[float, ...]) -> None:
    assert expected == Polyline._cumulative_distances(points)


@pytest.mark.parametrize(
    ("points", "expected"),
    [
        ([(0.0, 0.0, 0.0)], 0.0),
        ([(0.0, 0.0, 0.0), (0.0, 0.0, 2.0), (3.0, 0.0, 6.0)], 7.0),
    ],
)
def test_length(points: list[Vector3], expected: float) -> None:
    assert expected == Polyline(points).length


@pytest.mark.parametrize(
    ("points", "distance_along", "expected"),
    [
        ([(1.0, 2.0, 3.0)], 5.0, PolylineSample(0, 0.0, (1.0, 2.0, 3.0))),
        ([(0.0, 0.0, 0.0), (0.0, 0.0, 2.0), (0.0, 0.0, 6.0)], -1.0, PolylineSample(0, 0.0, (0.0, 0.0, 0.0))),
        ([(0.0, 0.0, 0.0), (0.0, 0.0, 2.0), (0.0, 0.0, 6.0)], 1.0, PolylineSample(0, 0.5, (0.0, 0.0, 1.0))),
        ([(0.0, 0.0, 0.0), (0.0, 0.0, 2.0), (0.0, 0.0, 6.0)], 3.0, PolylineSample(1, 0.25, (0.0, 0.0, 3.0))),
        ([(0.0, 0.0, 0.0), (0.0, 0.0, 2.0), (0.0, 0.0, 6.0)], 9.0, PolylineSample(1, 1.0, (0.0, 0.0, 6.0))),
        ([(0.0, 0.0, 0.0), (0.0, 0.0, 1.0), (0.0, 0.0, 1.0)], 1.0, PolylineSample(1, 0.0, (0.0, 0.0, 1.0))),
    ],
)
def test_sample(points: list[Vector3], distance_along: float, expected: PolylineSample) -> None:
    assert expected == Polyline(points).sample(distance_along)


@pytest.mark.parametrize(
    ("points", "segment", "expected"),
    [
        ([(1.0, 2.0, 3.0)], 0, (0.0, 0.0, 1.0)),
        ([(0.0, 0.0, 0.0), (2.0, 0.0, 0.0), (2.0, 3.0, 0.0)], 0, (1.0, 0.0, 0.0)),
        ([(0.0, 0.0, 0.0), (2.0, 0.0, 0.0), (2.0, 3.0, 0.0)], 1, (0.0, 1.0, 0.0)),
        ([(0.0, 0.0, 0.0), (2.0, 0.0, 0.0), (2.0, 3.0, 0.0)], -4, (1.0, 0.0, 0.0)),
        ([(0.0, 0.0, 0.0), (2.0, 0.0, 0.0), (2.0, 3.0, 0.0)], 7, (0.0, 1.0, 0.0)),
    ],
)
def test_direction(points: list[Vector3], segment: int, expected: Vector3) -> None:
    assert expected == Polyline(points).direction(segment)

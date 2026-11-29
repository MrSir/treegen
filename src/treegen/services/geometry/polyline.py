import bisect
from collections.abc import Iterable
from dataclasses import dataclass

from treegen.constants import GEOMETRY_EPSILON, UP
from treegen.services.geometry import vector_math


@dataclass(frozen=True)
class PolylineSample:
    segment: int
    fraction: float
    position: vector_math.Vector3


class Polyline:
    def __init__(self, points: Iterable[vector_math.Vector3]) -> None:
        self._points = tuple(points)
        self._distances = self._cumulative_distances(self._points)

    @staticmethod
    def _cumulative_distances(points: tuple[vector_math.Vector3, ...]) -> tuple[float, ...]:
        distances = [0.0]
        for previous, current in zip(points, points[1:]):
            distances.append(distances[-1] + vector_math.distance(previous, current))
        return tuple(distances)

    @property
    def length(self) -> float:
        return self._distances[-1]

    def sample(self, distance_along: float) -> PolylineSample:
        if len(self._points) < 2:
            return PolylineSample(0, 0.0, self._points[0])
        clamped = min(max(distance_along, 0.0), self.length)
        segment = min(bisect.bisect_right(self._distances, clamped) - 1, len(self._points) - 2)
        span = self._distances[segment + 1] - self._distances[segment]
        fraction = 0.0 if span < GEOMETRY_EPSILON else (clamped - self._distances[segment]) / span
        return PolylineSample(
            segment,
            fraction,
            vector_math.lerp(self._points[segment], self._points[segment + 1], fraction),
        )

    def direction(self, segment: int) -> vector_math.Vector3:
        if len(self._points) < 2:
            return UP
        clamped = min(max(segment, 0), len(self._points) - 2)
        return vector_math.normalize(vector_math.subtract(self._points[clamped + 1], self._points[clamped]))

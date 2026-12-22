import math
import random

from treegen.services.geometry import vector_math
from treegen.services.geometry.vector_math import Vector3
from treegen.services.species.species_parameters import Gnarl


class GnarlOffsets:
    def __init__(self, gnarl: Gnarl | None, rng: random.Random) -> None:
        self._gnarl = gnarl
        self._rng = rng
        self._points: list[Vector3] = [(0.0, 0.0, 0.0)]

    def at(self, distance_along: float, heading: Vector3) -> Vector3:
        if self._gnarl is None:
            return (0.0, 0.0, 0.0)
        passed = distance_along / self._gnarl.spacing
        while len(self._points) <= math.floor(passed) + 1:
            self._points.append(self._point(self._gnarl.amplitude, heading))
        index = math.floor(passed)
        return vector_math.lerp(self._points[index], self._points[index + 1], passed - index)

    def _point(self, amplitude: float, heading: Vector3) -> Vector3:
        side = vector_math.rotate(vector_math.perpendicular(heading), heading, self._rng.uniform(0.0, 2.0 * math.pi))
        return vector_math.scale(side, amplitude)

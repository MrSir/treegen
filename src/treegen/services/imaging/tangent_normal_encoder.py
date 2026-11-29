from collections.abc import Sequence
from dataclasses import dataclass
from typing import cast

from treegen.constants import TANGENT_NORMAL_ENCODE_OFFSET, TANGENT_NORMAL_ENCODE_SCALE
from treegen.services.geometry import vector_math
from treegen.services.geometry.vector_math import Vector3


@dataclass(frozen=True)
class CaptureBasis:
    right: Vector3
    up: Vector3
    forward: Vector3


class TangentNormalEncoder:
    def __init__(self, basis: CaptureBasis) -> None:
        self._basis = basis

    def tangent(self, world_normal: Sequence[float]) -> Vector3:
        unit = vector_math.normalize(cast(Vector3, world_normal))
        return (
            vector_math.dot(unit, self._basis.right),
            -vector_math.dot(unit, self._basis.up),
            -vector_math.dot(unit, self._basis.forward),
        )

    def encode(self, world_normal: Sequence[float]) -> tuple[float, ...]:
        return tuple(
            TANGENT_NORMAL_ENCODE_OFFSET + TANGENT_NORMAL_ENCODE_SCALE * value for value in self.tangent(world_normal)
        )

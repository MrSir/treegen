import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from treegen.constants import SILHOUETTE_CELL_SIZE, SILHOUETTE_VIEW_AXES
from treegen.services.geometry import vector_math
from treegen.services.meshing.mesh_data import MeshPart, TreeMeshData


@dataclass(frozen=True)
class CardCoverage:
    area: float
    silhouette_area: float

    @property
    def silhouette_ratio(self) -> float:
        return 0.0 if self.silhouette_area <= 0.0 else self.area / self.silhouette_area


class PartAreaMeasure(Protocol):
    def area(self, part: MeshPart, /) -> float: ...


class CardAreaMeasure:
    def area(self, part: MeshPart) -> float:
        return sum(self._triangle_area(part, triangle) for triangle in part.triangles)

    @staticmethod
    def _triangle_area(part: MeshPart, triangle: Sequence[int]) -> float:
        first, second, third = (part.positions[index] for index in triangle)
        return 0.5 * vector_math.length(
            vector_math.cross(vector_math.subtract(second, first), vector_math.subtract(third, first)),
        )


class SideSilhouetteMeasure:
    def __init__(
        self,
        cell_size: float = SILHOUETTE_CELL_SIZE,
        view_axes: Sequence[int] = SILHOUETTE_VIEW_AXES,
    ) -> None:
        self._cell_size = cell_size
        self._view_axes = view_axes

    def area(self, part: MeshPart) -> float:
        return sum(self._projected_area(part, axis) for axis in self._view_axes) / len(self._view_axes)

    def _projected_area(self, part: MeshPart, axis: int) -> float:
        kept = [index for index in range(3) if index != axis]
        covered: set[tuple[int, int]] = set()
        for triangle in part.triangles:
            covered.update(self._covered_cells([tuple(part.positions[i][k] for k in kept) for i in triangle]))
        return len(covered) * self._cell_size * self._cell_size

    def _covered_cells(self, corners: list[tuple[float, ...]]) -> list[tuple[int, int]]:
        if self._signed_area(corners) < 0.0:
            corners = corners[::-1]
        low = [math.floor(min(corner[k] for corner in corners) / self._cell_size) for k in (0, 1)]
        high = [math.floor(max(corner[k] for corner in corners) / self._cell_size) for k in (0, 1)]
        return [
            (column, row)
            for column in range(low[0], high[0] + 1)
            for row in range(low[1], high[1] + 1)
            if self._contains(corners, ((column + 0.5) * self._cell_size, (row + 0.5) * self._cell_size))
        ]

    @staticmethod
    def _signed_area(corners: list[tuple[float, ...]]) -> float:
        (ax, ay), (bx, by), (cx, cy) = corners
        return (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)

    @staticmethod
    def _contains(corners: list[tuple[float, ...]], point: tuple[float, float]) -> bool:
        return all(
            (end[0] - start[0]) * (point[1] - start[1]) - (end[1] - start[1]) * (point[0] - start[0]) >= 0.0
            for start, end in zip(corners, corners[1:] + corners[:1])
        )


class CardCoverageMeasure:
    def __init__(self, area_measure: PartAreaMeasure, silhouette_measure: PartAreaMeasure) -> None:
        self._area_measure = area_measure
        self._silhouette_measure = silhouette_measure

    def measure(self, lods: Sequence[TreeMeshData]) -> tuple[CardCoverage, ...]:
        silhouette = self._silhouette_measure.area(lods[0].cards)
        return tuple(CardCoverage(self._area_measure.area(lod.cards), silhouette) for lod in lods)


def create_card_coverage_measure() -> CardCoverageMeasure:
    return CardCoverageMeasure(CardAreaMeasure(), SideSilhouetteMeasure())

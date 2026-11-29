from collections.abc import Iterable
from dataclasses import dataclass

from treegen.constants import STILL_WIND_WEIGHT
from treegen.services.geometry.vector_math import Vector3
from treegen.services.meshing.mesh_data import MeshPart, Vector2


@dataclass(frozen=True)
class MergedMesh:
    positions: tuple[Vector3, ...]
    normals: tuple[Vector3, ...]
    uvs: tuple[Vector2, ...]
    triangles: tuple[tuple[int, ...], ...]
    triangle_parts: tuple[int, ...]
    wind_weights: tuple[float, ...] = ()


class MeshMerger:
    def merge(self, parts: Iterable[MeshPart]) -> MergedMesh:
        positions: list[Vector3] = []
        normals: list[Vector3] = []
        uvs: list[Vector2] = []
        triangles: list[tuple[int, ...]] = []
        triangle_parts: list[int] = []
        wind_weights: list[float] = []
        for part_index, part in enumerate(parts):
            offset = len(positions)
            positions.extend(part.positions)
            normals.extend(part.normals)
            uvs.extend(part.uvs)
            wind_weights.extend(part.wind_weights or (STILL_WIND_WEIGHT,) * len(part.positions))
            triangles.extend(tuple(index + offset for index in triangle) for triangle in part.triangles)
            triangle_parts.extend([part_index] * part.triangle_count)
        return MergedMesh(
            tuple(positions),
            tuple(normals),
            tuple(uvs),
            tuple(triangles),
            tuple(triangle_parts),
            tuple(wind_weights),
        )

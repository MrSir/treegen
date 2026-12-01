from dataclasses import dataclass
from typing import Any

import bpy
import numpy


@dataclass(frozen=True)
class MeshSnapshot:
    name: str
    triangle_count: int
    polygon_sizes: frozenset[int]
    slots: tuple[str, ...]
    slot_triangles: tuple[int, ...]
    positions: Any
    dimensions: tuple[float, ...]


@dataclass(frozen=True)
class SceneSnapshot:
    meshes: dict[str, MeshSnapshot]


class SceneSnapshotTaker:
    def mesh(self, mesh_object: Any) -> MeshSnapshot:
        mesh = mesh_object.data
        matrix = numpy.array(mesh_object.matrix_world)
        indices = self._material_indices(mesh)
        return MeshSnapshot(
            name=mesh_object.name,
            triangle_count=len(mesh.polygons),
            polygon_sizes=frozenset(len(polygon.vertices) for polygon in mesh.polygons),
            slots=tuple(slot.material.name for slot in mesh_object.material_slots),
            slot_triangles=tuple(int((indices == slot).sum()) for slot in range(len(mesh_object.material_slots))),
            positions=self._positions(mesh) @ matrix[:3, :3].T + matrix[:3, 3],
            dimensions=tuple(mesh_object.dimensions),
        )

    def scene(self) -> SceneSnapshot:
        return SceneSnapshot(
            meshes={
                scene_object.name: self.mesh(scene_object)
                for scene_object in bpy.data.objects
                if scene_object.type == "MESH"
            },
        )

    @staticmethod
    def _positions(mesh: Any) -> Any:
        positions = numpy.empty(len(mesh.vertices) * 3, dtype=numpy.float64)
        mesh.vertices.foreach_get("co", positions)
        return positions.reshape(-1, 3)

    @staticmethod
    def _material_indices(mesh: Any) -> Any:
        indices = numpy.empty(len(mesh.polygons), dtype=numpy.int64)
        mesh.polygons.foreach_get("material_index", indices)
        return indices

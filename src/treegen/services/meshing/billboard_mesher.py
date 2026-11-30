import math
from collections.abc import Sequence
from dataclasses import dataclass

from treegen.constants import BILLBOARD_FIN_ROWS, BILLBOARD_FINS, BILLBOARD_VIEW_DIRECTIONS, UP
from treegen.services.geometry import vector_math
from treegen.services.geometry.vector_math import Vector3
from treegen.services.meshing.mesh_data import MeshPart, MeshPartBuilder, TreeMeshData, Vector2


@dataclass(frozen=True)
class BillboardFrame:
    axis: tuple[float, float]
    base: float
    height: float
    radius: float

    def centre(self) -> Vector3:
        return (self.axis[0], self.axis[1], self.base + self.height * 0.5)


class BillboardFrameMeasure:
    def measure(self, tree_mesh_data: TreeMeshData, axis: Sequence[float]) -> BillboardFrame:
        positions = tree_mesh_data.bark.positions + tree_mesh_data.cards.positions
        base = min(position[2] for position in positions)
        return BillboardFrame(
            axis=(axis[0], axis[1]),
            base=base,
            height=max(position[2] for position in positions) - base,
            radius=max(math.hypot(position[0] - axis[0], position[1] - axis[1]) for position in positions),
        )


class BillboardMesher:
    def mesh(self, frame: BillboardFrame) -> MeshPart:
        builder = MeshPartBuilder()
        for angle, view, axis_u, rim_u in BILLBOARD_FINS:
            self._add_fin(builder, frame, math.radians(angle), BILLBOARD_VIEW_DIRECTIONS[view], axis_u, rim_u)
        return builder.build()

    def _add_fin(
        self,
        builder: MeshPartBuilder,
        frame: BillboardFrame,
        angle: float,
        view_direction: Vector3,
        axis_u: float,
        rim_u: float,
    ) -> None:
        outward = (math.cos(angle), math.sin(angle), 0.0)
        normal = self._fin_normal(outward, view_direction)
        clockwise = vector_math.dot(vector_math.cross(outward, UP), normal) < 0.0
        for row in range(BILLBOARD_FIN_ROWS):
            corners = self._row_corners(frame, outward, row, axis_u, rim_u)
            first = builder.vertex_count
            for position, uv in corners:
                builder.add_vertex(position, normal, uv)
            order = (0, 3, 2, 1) if clockwise else (0, 1, 2, 3)
            builder.add_triangle(first + order[0], first + order[1], first + order[2])
            builder.add_triangle(first + order[0], first + order[2], first + order[3])

    @staticmethod
    def _fin_normal(outward: Vector3, view_direction: Vector3) -> Vector3:
        normal = vector_math.cross(UP, outward)
        if vector_math.dot(normal, view_direction) > 0.0:
            return vector_math.scale(normal, -1.0)
        return normal

    @staticmethod
    def _row_corners(
        frame: BillboardFrame,
        outward: Vector3,
        row: int,
        axis_u: float,
        rim_u: float,
    ) -> tuple[tuple[Vector3, Vector2], ...]:
        low = row / BILLBOARD_FIN_ROWS
        high = (row + 1) / BILLBOARD_FIN_ROWS
        axis_low = (frame.axis[0], frame.axis[1], frame.base + frame.height * low)
        axis_high = (frame.axis[0], frame.axis[1], frame.base + frame.height * high)
        rim = vector_math.scale(outward, frame.radius)
        return (
            (axis_low, (axis_u, low)),
            (vector_math.add(axis_low, rim), (rim_u, low)),
            (vector_math.add(axis_high, rim), (rim_u, high)),
            (axis_high, (axis_u, high)),
        )

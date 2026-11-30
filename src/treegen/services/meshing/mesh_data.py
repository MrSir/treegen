from dataclasses import dataclass, field
from typing import TypeAlias

from treegen.constants import STILL_WIND_WEIGHT
from treegen.services.geometry.vector_math import Vector3

Vector2: TypeAlias = tuple[float, float]
Triangle: TypeAlias = tuple[int, int, int]


@dataclass(frozen=True)
class MeshPart:
    positions: tuple[Vector3, ...] = ()
    normals: tuple[Vector3, ...] = ()
    uvs: tuple[Vector2, ...] = ()
    triangles: tuple[Triangle, ...] = ()
    wind_weights: tuple[float, ...] = ()

    @property
    def triangle_count(self) -> int:
        return len(self.triangles)


class MeshPartBuilder:
    def __init__(self) -> None:
        self._positions: list[Vector3] = []
        self._normals: list[Vector3] = []
        self._uvs: list[Vector2] = []
        self._triangles: list[Triangle] = []
        self._wind_weights: list[float] = []

    @property
    def vertex_count(self) -> int:
        return len(self._positions)

    def add_vertex(
        self,
        position: Vector3,
        normal: Vector3,
        uv: Vector2,
        wind_weight: float = STILL_WIND_WEIGHT,
    ) -> int:
        self._positions.append(position)
        self._normals.append(normal)
        self._uvs.append(uv)
        self._wind_weights.append(wind_weight)
        return len(self._positions) - 1

    def add_triangle(self, first: int, second: int, third: int) -> None:
        self._triangles.append((first, second, third))

    def build(self) -> MeshPart:
        return MeshPart(
            tuple(self._positions),
            tuple(self._normals),
            tuple(self._uvs),
            tuple(self._triangles),
            tuple(self._wind_weights),
        )


@dataclass(frozen=True)
class TreeMeshData:
    lod: int
    bark: MeshPart
    cards: MeshPart
    branch_ids: frozenset[int] = field(default_factory=frozenset)

    @property
    def bark_triangle_count(self) -> int:
        return self.bark.triangle_count

    @property
    def card_triangle_count(self) -> int:
        return self.cards.triangle_count

    @property
    def triangle_count(self) -> int:
        return self.bark_triangle_count + self.card_triangle_count

    @property
    def card_share(self) -> float:
        return 0.0 if self.triangle_count == 0 else self.card_triangle_count / self.triangle_count

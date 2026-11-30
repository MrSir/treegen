import math
import random
from collections.abc import Iterable
from dataclasses import dataclass

from treegen.constants import (
    CARD_POSITION_JITTER,
    CARD_SIZE_JITTER_FRACTION,
    CARD_TILT_JITTER_DEGREES,
)
from treegen.services.geometry import vector_math
from treegen.services.geometry.polyline import Polyline
from treegen.services.geometry.vector_math import Vector3
from treegen.services.meshing.mesh_data import Vector2
from treegen.services.skeleton.branch_skeleton import Branch, BranchSkeleton
from treegen.services.species.species_parameters import LeafCardParameters, UvScales


@dataclass(frozen=True)
class AtlasCell:
    column: int
    row: int


@dataclass(frozen=True)
class LeafCard:
    branch_id: int
    rank: float
    corners: tuple[Vector3, ...]
    normal: Vector3
    uvs: tuple[Vector2, ...]
    cell: AtlasCell


class CardPlacer:
    def place(
        self,
        skeleton: BranchSkeleton,
        twigs: Iterable[Branch],
        leaf_cards: LeafCardParameters,
        uv_scales: UvScales,
        rng: random.Random,
    ) -> tuple[LeafCard, ...]:
        return tuple(card for twig in twigs for card in self._place_on_twig(skeleton, twig, leaf_cards, uv_scales, rng))

    def _place_on_twig(
        self,
        skeleton: BranchSkeleton,
        twig: Branch,
        leaf_cards: LeafCardParameters,
        uv_scales: UvScales,
        rng: random.Random,
    ) -> list[LeafCard]:
        polyline = Polyline(skeleton.points(twig))
        count = max(1, round(polyline.length * leaf_cards.per_metre)) if leaf_cards.per_metre > 0.0 else 0
        return [self._card(twig, polyline, leaf_cards, uv_scales, (slot, count), rng) for slot in range(count)]

    def _card(
        self,
        twig: Branch,
        polyline: Polyline,
        leaf_cards: LeafCardParameters,
        uv_scales: UvScales,
        slot_of_count: tuple[int, int],
        rng: random.Random,
    ) -> LeafCard:
        slot, count = slot_of_count
        sample = polyline.sample(
            polyline.length * (slot + 0.5 + rng.uniform(-CARD_POSITION_JITTER, CARD_POSITION_JITTER)) / count,
        )
        direction = polyline.direction(sample.segment)
        roll = rng.uniform(0.0, 2.0 * math.pi)
        tilt = math.radians(leaf_cards.tilt + rng.uniform(-CARD_TILT_JITTER_DEGREES, CARD_TILT_JITTER_DEGREES))
        size = 1.0 + rng.uniform(-CARD_SIZE_JITTER_FRACTION, CARD_SIZE_JITTER_FRACTION)
        side = self._hung(
            vector_math.rotate(vector_math.perpendicular(direction), direction, roll),
            direction,
            tilt,
            leaf_cards.hang,
        )
        up = vector_math.rotate(direction, side, tilt)
        cell = AtlasCell(rng.randrange(leaf_cards.atlas_grid), rng.randrange(leaf_cards.atlas_grid))
        return LeafCard(
            branch_id=twig.identifier,
            rank=rng.random(),
            corners=self._corners(sample.position, side, up, leaf_cards.width * size, leaf_cards.height * size),
            normal=vector_math.normalize(vector_math.cross(side, up)),
            uvs=self._uvs(cell, leaf_cards.atlas_grid, uv_scales),
            cell=cell,
        )

    @staticmethod
    def _hung(side: Vector3, direction: Vector3, tilt: float, hang: bool) -> Vector3:
        if not hang:
            return side
        flipped = vector_math.scale(side, -1.0)
        if vector_math.rotate(direction, flipped, tilt)[2] < vector_math.rotate(direction, side, tilt)[2]:
            return flipped
        return side

    @staticmethod
    def _corners(
        anchor: Vector3,
        side: Vector3,
        up: Vector3,
        width: float,
        height: float,
    ) -> tuple[Vector3, Vector3, Vector3, Vector3]:
        half_side = vector_math.scale(side, 0.5 * width)
        tip = vector_math.add(anchor, vector_math.scale(up, height))
        return (
            vector_math.subtract(anchor, half_side),
            vector_math.add(anchor, half_side),
            vector_math.add(tip, half_side),
            vector_math.subtract(tip, half_side),
        )

    @staticmethod
    def _uvs(cell: AtlasCell, grid: int, uv_scales: UvScales) -> tuple[Vector2, Vector2, Vector2, Vector2]:
        cell_size = 1.0 / grid
        left = cell.column * cell_size + 0.5 * (1.0 - uv_scales.card_u) * cell_size
        bottom = cell.row * cell_size + 0.5 * (1.0 - uv_scales.card) * cell_size
        right = left + uv_scales.card_u * cell_size
        top = bottom + uv_scales.card * cell_size
        return ((left, bottom), (right, bottom), (right, top), (left, top))
